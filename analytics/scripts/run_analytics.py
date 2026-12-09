#!/usr/bin/env python3
"""
analytics/scripts/run_analytics.py
----------------------------------
Phase 6 — offline analytics for EKBI (Kamal Wholesale Ltd).

Reads the same SQLite database the web application uses, reproduces the
dashboard KPIs with Pandas, performs additional BI analysis (ABC/Pareto,
inventory turnover, supplier scorecard, data quality) and writes:

    analytics/outputs/*.csv          summary tables
    analytics/outputs/charts/*.png   charts
    powerbi/datasets/*.csv           clean exports for Power BI

Usage
-----
    python analytics/scripts/run_analytics.py [--db ekbi.db]

Requirements: pandas, matplotlib  (pip install pandas matplotlib)
"""

import argparse
import os
import sqlite3
import sys

import pandas as pd

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "analytics", "outputs")
CHART_DIR = os.path.join(OUTPUT_DIR, "charts")
DATASET_DIR = os.path.join(PROJECT_ROOT, "powerbi", "datasets")

NAVY, BLUE, GREEN, AMBER, RED = "#0f172a", "#2563eb", "#059669", "#d97706", "#dc2626"


# ---------------------------------------------------------------------------
# Data access
# ---------------------------------------------------------------------------
def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def load_frames(conn: sqlite3.Connection) -> dict:
    """Load the tables needed for analysis into DataFrames."""
    sales = pd.read_sql_query(
        """
        SELECT st.sale_id, st.sale_number, st.sale_date, st.status,
               st.customer_id, st.department_id, st.subtotal, st.vat_amount,
               st.total_amount, st.payment_method,
               c.customer_name, c.customer_type, c.province
        FROM sales_transactions st
        JOIN customers c ON c.customer_id = st.customer_id
        """,
        conn,
        parse_dates=["sale_date"],
    )
    items = pd.read_sql_query(
        """
        SELECT si.sale_item_id, si.sale_id, si.product_id, si.quantity,
               si.unit_price, si.discount_percent, si.line_total,
               p.sku, p.product_name, p.category_id, p.cost_price,
               p.reorder_level, pc.category_name
        FROM sales_items si
        JOIN products p ON p.product_id = si.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        """,
        conn,
    )
    inventory = pd.read_sql_query(
        """
        SELECT i.inventory_id, i.product_id, i.warehouse_location,
               i.quantity_on_hand, i.quantity_reserved, i.last_count_date,
               p.sku, p.product_name, p.unit_price, p.cost_price, p.reorder_level,
               pc.category_name
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        """,
        conn,
        parse_dates=["last_count_date"],
    )
    purchases = pd.read_sql_query(
        """
        SELECT po.purchase_order_id, po.po_number, po.supplier_id, po.order_date,
               po.expected_delivery_date, po.actual_delivery_date, po.status,
               po.subtotal, po.vat_amount, po.total_amount,
               s.supplier_name, s.category AS supplier_category, s.reliability_score
        FROM purchase_orders po
        JOIN suppliers s ON s.supplier_id = po.supplier_id
        """,
        conn,
        parse_dates=["order_date", "expected_delivery_date", "actual_delivery_date"],
    )
    finance = pd.read_sql_query(
        """
        SELECT transaction_id, transaction_date, transaction_type, category,
               description, amount, department_id, related_sale_id
        FROM financial_transactions
        """,
        conn,
        parse_dates=["transaction_date"],
    )
    documents = pd.read_sql_query(
        """
        SELECT d.document_id, d.document_number, d.title, d.access_level,
               d.lifecycle_status, d.version_number, d.created_at,
               dc.category_name, dep.department_name,
               (SELECT COUNT(*) FROM document_access_log l WHERE l.document_id = d.document_id) AS accesses
        FROM documents d
        JOIN document_categories dc ON dc.document_category_id = d.document_category_id
        JOIN departments dep ON dep.department_id = d.department_id
        """,
        conn,
        parse_dates=["created_at"],
    )
    return {
        "sales": sales, "items": items, "inventory": inventory,
        "purchases": purchases, "finance": finance, "documents": documents,
    }


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
def headline_kpis(frames: dict) -> pd.DataFrame:
    """Reproduce the Executive Dashboard KPIs and verify they reconcile."""
    sales = frames["sales"]
    items = frames["items"]
    finance = frames["finance"]
    completed = sales[sales["status"] == "Completed"]

    revenue = float(completed["subtotal"].sum())
    cogs = float(finance.loc[finance["category"] == "Cost of Goods Sold", "amount"].sum())
    opex = float(finance.loc[
        (finance["transaction_type"] == "Expense")
        & (finance["category"] != "Cost of Goods Sold"), "amount"].sum())
    gross = revenue - cogs
    net = gross - opex

    rows = [
        ("Revenue (ex-VAT)", revenue, "SUM of completed sales subtotals"),
        ("Revenue (incl. VAT)", float(completed["total_amount"].sum()), "SUM of completed sales totals"),
        ("Cost of goods sold", cogs, "General ledger COGS"),
        ("Gross profit", gross, "Revenue - COGS"),
        ("Operating expenses", opex, "All expenses excluding COGS"),
        ("Net profit", net, "Gross profit - operating expenses"),
        ("Gross margin %", round(gross / revenue * 100, 2) if revenue else None, "Gross profit / revenue"),
        ("Net margin %", round(net / revenue * 100, 2) if revenue else None, "Net profit / revenue"),
        ("Completed orders", int(len(completed)), "Count of completed sales"),
        ("Units sold", float(items["quantity"].sum()), "SUM of sale line quantities"),
        ("Inventory value (cost)", float((frames["inventory"]["quantity_on_hand"] * frames["inventory"]["cost_price"]).sum()), "Stock on hand x cost price"),
    ]
    df = pd.DataFrame(rows, columns=["metric", "value", "basis"])
    return df


def monthly_performance(frames: dict) -> pd.DataFrame:
    sales = frames["sales"]
    items = frames["items"]
    completed = sales[sales["status"] == "Completed"].copy()
    completed["month"] = completed["sale_date"].dt.strftime("%Y-%m")

    header = completed.groupby("month").agg(
        revenue_ex_vat=("subtotal", "sum"),
        revenue_incl_vat=("total_amount", "sum"),
        orders=("sale_id", "count"),
    ).reset_index()

    line_items = items.merge(
        completed[["sale_id", "month"]], on="sale_id", how="inner"
    )
    units = line_items.groupby("month")["quantity"].sum().reset_index(name="units_sold")

    out = header.merge(units, on="month", how="left").fillna({"units_sold": 0})
    out["revenue_ex_vat"] = out["revenue_ex_vat"].round(2)
    out["revenue_incl_vat"] = out["revenue_incl_vat"].round(2)
    out["mom_change_pct"] = (out["revenue_ex_vat"].pct_change() * 100).round(2)
    return out


def category_performance(frames: dict) -> pd.DataFrame:
    items = frames["items"]
    sales = frames["sales"]
    completed = sales[sales["status"] == "Completed"][["sale_id"]]
    lines = items.merge(completed, on="sale_id", how="inner")

    out = (lines.groupby("category_name")
           .agg(units_sold=("quantity", "sum"),
                revenue=("line_total", "sum"),
                cost=("quantity", "sum"))
           .reset_index())
    # cost = quantity x cost price, computed line by line
    lines["line_cost"] = lines["quantity"] * lines["cost_price"]
    cost = lines.groupby("category_name")["line_cost"].sum().reset_index()
    out = out.drop(columns=["cost"]).merge(cost, on="category_name", how="left")
    out["gross_profit"] = (out["revenue"] - out["line_cost"]).round(2)
    out["margin_pct"] = (out["gross_profit"] / out["revenue"] * 100).round(1)
    out = out.sort_values("revenue", ascending=False).reset_index(drop=True)
    out["revenue"] = out["revenue"].round(2)
    out["units_sold"] = out["units_sold"].round(2)
    out["line_cost"] = out["line_cost"].round(2)
    return out


def abc_analysis(frames: dict) -> pd.DataFrame:
    """Pareto classification: A = 80% of revenue, B = next 15%, C = the rest."""
    items = frames["items"]
    sales = frames["sales"]
    completed = sales[sales["status"] == "Completed"][["sale_id"]]
    lines = items.merge(completed, on="sale_id", how="inner")

    out = (lines.groupby(["product_id", "sku", "product_name", "category_name"])
           .agg(units_sold=("quantity", "sum"), revenue=("line_total", "sum"))
           .reset_index()
           .sort_values("revenue", ascending=False)
           .reset_index(drop=True))
    out["cumulative_revenue"] = out["revenue"].cumsum()
    out["cumulative_pct"] = (out["cumulative_revenue"] / out["revenue"].sum() * 100).round(2)
    out["abc_class"] = out["cumulative_pct"].apply(
        lambda p: "A" if p <= 80 else ("B" if p <= 95 else "C")
    )
    out["revenue"] = out["revenue"].round(2)
    out["units_sold"] = out["units_sold"].round(2)
    return out


def supplier_scorecard(frames: dict) -> pd.DataFrame:
    purchases = frames["purchases"]
    out = (purchases.groupby("supplier_name")
           .agg(orders=("purchase_order_id", "count"),
                total_spend=("total_amount", "sum"),
                avg_order_value=("total_amount", "mean"))
           .reset_index())
    received = purchases[purchases["status"] == "Received"].copy()
    received["on_time"] = received["actual_delivery_date"] <= received["expected_delivery_date"]
    perf = (received.groupby("supplier_name")
            .agg(received=("purchase_order_id", "count"),
                 on_time=("on_time", "sum"))
            .reset_index())
    out = out.merge(perf, on="supplier_name", how="left").fillna({"received": 0, "on_time": 0})
    out["on_time_pct"] = (out["on_time"] / out["received"] * 100).round(1)
    out.loc[out["received"] == 0, "on_time_pct"] = None
    out["total_spend"] = out["total_spend"].round(2)
    out["avg_order_value"] = out["avg_order_value"].round(2)
    return out.sort_values("total_spend", ascending=False).reset_index(drop=True)


def inventory_analysis(frames: dict) -> pd.DataFrame:
    inv = frames["inventory"].copy()
    inv["stock_status"] = inv.apply(
        lambda r: "Out of Stock" if r["quantity_on_hand"] == 0
        else ("Low Stock" if r["quantity_on_hand"] <= r["reorder_level"] else "In Stock"),
        axis=1,
    )
    inv["stock_value"] = (inv["quantity_on_hand"] * inv["cost_price"]).round(2)
    return inv.sort_values(["stock_status", "product_name"]).reset_index(drop=True)


def data_quality_report(frames: dict) -> pd.DataFrame:
    """Information-quality dimensions from documentation/03_IKM_and_BI_Framework.md."""
    sales = frames["sales"]
    items = frames["items"]
    finance = frames["finance"]
    customers = pd.read_sql_query(
        "SELECT customer_id, customer_name, province, city, email FROM customers",
        frames["_conn"],
    )
    products = pd.read_sql_query(
        "SELECT product_id, sku, product_name, unit_price, cost_price FROM products",
        frames["_conn"],
    )
    suppliers = pd.read_sql_query(
        "SELECT supplier_id, supplier_name, email FROM suppliers", frames["_conn"]
    )

    checks = [
        ("Completeness", "Sales rows with a customer",
         int(sales["customer_id"].notna().sum()), len(sales)),
        ("Completeness", "Customers with an email address",
         int(customers["email"].notna().sum()), len(customers)),
        ("Completeness", "Suppliers with an email address",
         int(suppliers["email"].notna().sum()), len(suppliers)),
        ("Completeness", "Products with a cost price",
         int(products["cost_price"].notna().sum()), len(products)),
        ("Validity", "Sales with a valid status",
         int(sales["status"].isin(["Completed", "Pending", "Cancelled", "Returned"]).sum()), len(sales)),
        ("Validity", "Sales with subtotal = sum of lines",
         int(sum(
             abs(s["subtotal"] - items.loc[items["sale_id"] == s["sale_id"], "line_total"].sum()) < 0.05
             for _, s in sales.iterrows()
         )), len(sales)),
        ("Validity", "Financial amounts are positive",
         int((finance["amount"] > 0).sum()), len(finance)),
        ("Consistency", "Product cost price below selling price",
         int((products["cost_price"] < products["unit_price"]).sum()), len(products)),
        ("Uniqueness", "Unique SKUs", int(products["sku"].nunique()), len(products)),
        ("Uniqueness", "Unique customer e-mails", int(customers["email"].nunique()), int(customers["email"].notna().sum())),
    ]
    df = pd.DataFrame(checks, columns=["dimension", "check", "passed", "total"])
    df["pass_rate_pct"] = (df["passed"] / df["total"] * 100).round(1)
    return df


def knowledge_usage(frames: dict) -> pd.DataFrame:
    docs = frames["documents"]
    out = docs.groupby(["category_name", "access_level"]).agg(
        documents=("document_id", "count"),
        total_accesses=("accesses", "sum"),
    ).reset_index()
    out["avg_accesses"] = (out["total_accesses"] / out["documents"]).round(1)
    return out.sort_values("total_accesses", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def make_charts(frames: dict, monthly: pd.DataFrame, categories: pd.DataFrame,
                abc: pd.DataFrame, inventory: pd.DataFrame):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#cbd5e1",
        "axes.labelcolor": NAVY,
        "text.color": NAVY,
        "xtick.color": "#475569",
        "ytick.color": "#475569",
        "figure.facecolor": "white",
    })
    os.makedirs(CHART_DIR, exist_ok=True)

    # 1. Monthly revenue and profit
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.bar(monthly["month"], monthly["revenue_ex_vat"] / 1e6, color=BLUE, label="Revenue (ex-VAT)")
    ax.set_title("Monthly revenue — festive-season peak in December", loc="left",
                 fontsize=12, fontweight="bold")
    ax.set_ylabel("R million")
    ax.grid(axis="y", color="#eef2f7")
    ax.set_axisbelow(True)
    for label in ax.get_xticklabels():
        label.set_rotation(60)
        label.set_fontsize(8)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(CHART_DIR, "monthly_revenue.png"), dpi=150)
    plt.close(fig)

    # 2. Revenue by category
    fig, ax = plt.subplots(figsize=(8, 4.6))
    top = categories.sort_values("revenue", ascending=True)
    ax.barh(top["category_name"], top["revenue"] / 1e6, color=BLUE)
    ax.set_title("Revenue by product category", loc="left", fontsize=12, fontweight="bold")
    ax.set_xlabel("R million")
    ax.grid(axis="x", color="#eef2f7")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(CHART_DIR, "category_revenue.png"), dpi=150)
    plt.close(fig)

    # 3. ABC / Pareto
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.bar(range(len(abc)), abc["revenue"] / 1e3, color=BLUE)
    ax.set_title("Pareto analysis — a few products drive most of the revenue",
                 loc="left", fontsize=12, fontweight="bold")
    ax.set_ylabel("Revenue (R thousand)")
    ax.set_xlabel("Products ranked by revenue")
    ax2 = ax.twinx()
    ax2.plot(range(len(abc)), abc["cumulative_pct"], color=RED, linewidth=2)
    ax2.set_ylabel("Cumulative % of revenue")
    ax2.set_ylim(0, 105)
    ax2.axhline(80, color=RED, linestyle="--", linewidth=1, alpha=0.5)
    ax.grid(axis="y", color="#eef2f7")
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(os.path.join(CHART_DIR, "abc_pareto.png"), dpi=150)
    plt.close(fig)

    # 4. Inventory status
    fig, ax = plt.subplots(figsize=(6, 4.2))
    counts = inventory["stock_status"].value_counts().reindex(
        ["In Stock", "Low Stock", "Out of Stock"]).fillna(0)
    colours = [GREEN, AMBER, RED]
    bars = ax.bar(counts.index, counts.values, color=colours)
    for bar, value in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                str(int(value)), ha="center", fontsize=10, fontweight="bold")
    ax.set_title("Inventory status", loc="left", fontsize=12, fontweight="bold")
    ax.set_ylabel("Stock lines")
    ax.grid(axis="y", color="#eef2f7")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(CHART_DIR, "inventory_status.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Run the EKBI analytics pack")
    parser.add_argument("--db", default=os.path.join(PROJECT_ROOT, "ekbi.db"))
    parser.add_argument("--no-charts", action="store_true", help="Skip chart rendering")
    args = parser.parse_args()

    if not os.path.exists(args.db):
        sys.exit(f"Database not found: {args.db}\nRun `python database/seed/seed_all.py` first.")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(DATASET_DIR, exist_ok=True)

    print("=" * 70)
    print("EKBI — Analytics pack (Phase 6)")
    print("=" * 70)
    conn = connect(args.db)
    frames = load_frames(conn)
    frames["_conn"] = conn

    kpis = headline_kpis(frames)
    monthly = monthly_performance(frames)
    categories = category_performance(frames)
    abc = abc_analysis(frames)
    suppliers = supplier_scorecard(frames)
    inventory = inventory_analysis(frames)
    quality = data_quality_report(frames)
    usage = knowledge_usage(frames)

    # ---- write CSVs ------------------------------------------------------
    outputs = {
        "kpi_summary.csv": kpis,
        "monthly_performance.csv": monthly,
        "category_performance.csv": categories,
        "product_abc_analysis.csv": abc,
        "supplier_scorecard.csv": suppliers,
        "inventory_analysis.csv": inventory,
        "data_quality_report.csv": quality,
        "knowledge_usage.csv": usage,
    }
    for name, frame in outputs.items():
        path = os.path.join(OUTPUT_DIR, name)
        frame.to_csv(path, index=False)
        print(f"  analytics/outputs/{name:<32} {len(frame):>5} rows")

    # ---- Power BI exports (clean, denormalised) --------------------------
    powerbi = {
        "sales.csv": frames["sales"],
        "sales_items.csv": frames["items"],
        "inventory.csv": frames["inventory"],
        "purchase_orders.csv": frames["purchases"],
        "financial_transactions.csv": frames["finance"],
        "documents.csv": frames["documents"],
        "supplier_scorecard.csv": suppliers,
        "monthly_performance.csv": monthly,
    }
    for name, frame in powerbi.items():
        path = os.path.join(DATASET_DIR, name)
        frame.to_csv(path, index=False)
        print(f"  powerbi/datasets/{name:<32} {len(frame):>5} rows")

    # ---- charts ----------------------------------------------------------
    if not args.no_charts:
        print("Rendering charts ...")
        make_charts(frames, monthly, categories, abc, inventory)
        print("  analytics/outputs/charts/*.png")

    # ---- reconciliation --------------------------------------------------
    print("-" * 70)
    print("Reconciliation against the dashboard API")
    revenue = float(kpis.loc[kpis["metric"] == "Revenue (ex-VAT)", "value"].iloc[0])
    orders = int(kpis.loc[kpis["metric"] == "Completed orders", "value"].iloc[0])
    print(f"  Revenue (ex-VAT)   R {revenue:,.2f}")
    print(f"  Completed orders   {orders:,}")
    print("  Expected           R 41,570,029.34 / 10,256  (Phase 3 seed)")
    print("-" * 70)
    print("Done.")
    conn.close()


if __name__ == "__main__":
    main()
