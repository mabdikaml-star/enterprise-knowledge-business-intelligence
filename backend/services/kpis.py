"""
backend/services/kpis.py
------------------------
Executive dashboard KPIs (Module A).

Design notes
------------
* Revenue is reported **excluding VAT** (accounting basis). Invoice totals
  including VAT are returned separately so the UI can show both.
* Cost of goods sold comes from the general ledger for company-wide figures,
  and from the sales lines (quantity x cost price) for a single department,
  because purchase orders are not departmental.
* Trend percentages compare the latest trading month with the previous month
  and with the same month a year earlier (FR-A3).
"""

from sqlalchemy import text

from backend.app.extensions import db
from backend.utils.formatting import month_label, shift_month

def _one(sql: str, params: dict | None = None) -> dict:
    row = db.session.execute(text(sql), params or {}).mappings().first()
    return dict(row) if row else {}


def _all(sql: str, params: dict | None = None) -> list[dict]:
    return [dict(r) for r in db.session.execute(text(sql), params or {}).mappings().all()]


def latest_trading_month() -> str | None:
    """Most recent month that contains completed sales."""
    row = _one(
        "SELECT MAX(substr(CAST(sale_date AS TEXT), 1, 7)) AS m "
        "FROM sales_transactions WHERE status = 'Completed'"
    )
    return row.get("m")


def _pct(current: float, previous: float) -> float | None:
    """Percentage change, or None when there is no baseline."""
    if previous in (None, 0):
        return None
    return round((current - previous) / previous * 100, 1)


def executive_kpis(scope_dept: int | None = None) -> dict:
    """
    Build the KPI payload for the Executive Dashboard.

    `scope_dept` limits sales, COGS and expenses to one department (used when a
    Department Employee views the dashboard).
    """
    month = latest_trading_month()
    if month is None:
        return {"period": None, "totals": {}, "trends": {}, "alerts": {},
                "scope": "company" if scope_dept is None else "department"}

    prev_month = shift_month(month, -1)
    year_ago = shift_month(month, -12)

    dept_filter = " AND department_id = :dept" if scope_dept else ""
    fin_filter = " AND department_id = :dept" if scope_dept else ""
    params = {"dept": scope_dept} if scope_dept else {}

    # NOTE: sales_items has many rows per sale, so joining it to the header
    # before SUM() would multiply the invoice subtotal by the number of lines.
    # Header figures are therefore aggregated in their own subqueries.
    def sales_totals_sql(month_clause: str = "") -> str:
        where = f"status = 'Completed'{month_clause}{dept_filter}"
        return f"""
            SELECT
                (SELECT COALESCE(SUM(subtotal), 0) FROM sales_transactions
                  WHERE {where})                                   AS revenue_ex_vat,
                (SELECT COALESCE(SUM(total_amount), 0) FROM sales_transactions
                  WHERE {where})                                   AS revenue_incl_vat,
                (SELECT COUNT(*) FROM sales_transactions
                  WHERE {where})                                   AS orders,
                (SELECT COALESCE(SUM(si.quantity), 0)
                   FROM sales_items si
                   JOIN sales_transactions st ON st.sale_id = si.sale_id
                  WHERE st.status = 'Completed'
                    AND substr(CAST(st.sale_date AS TEXT), 1, 7) = :m
                    {'AND st.department_id = :dept' if scope_dept else ''}) AS units_sold
        """

    # ---- period revenue / orders ----------------------------------------
    month_clause = " AND substr(CAST(sale_date AS TEXT), 1, 7) = :m"
    period_sql = sales_totals_sql(month_clause)
    current = _one(period_sql, {**params, "m": month})
    previous = _one(period_sql, {**params, "m": prev_month})
    year_ago_row = _one(period_sql, {**params, "m": year_ago})

    # ---- lifetime totals --------------------------------------------------
    lifetime_sql = f"""
        SELECT
            (SELECT COALESCE(SUM(subtotal), 0) FROM sales_transactions
              WHERE status = 'Completed'{dept_filter})             AS revenue_ex_vat,
            (SELECT COALESCE(SUM(total_amount), 0) FROM sales_transactions
              WHERE status = 'Completed'{dept_filter})             AS revenue_incl_vat,
            (SELECT COUNT(*) FROM sales_transactions
              WHERE status = 'Completed'{dept_filter})             AS orders,
            (SELECT COALESCE(SUM(si.quantity), 0)
               FROM sales_items si
               JOIN sales_transactions st ON st.sale_id = si.sale_id
              WHERE st.status = 'Completed'{' AND st.department_id = :dept' if scope_dept else ''}) AS units_sold
    """
    lifetime = _one(lifetime_sql, params)

    # ---- costs ------------------------------------------------------------
    if scope_dept:
        cogs_sql = f"""
            SELECT COALESCE(SUM(si.quantity * p.cost_price), 0) AS cogs
            FROM sales_items si
            JOIN sales_transactions st ON st.sale_id = si.sale_id
            JOIN products p ON p.product_id = si.product_id
            WHERE st.status = 'Completed' AND st.department_id = :dept
        """
        cogs_params = {"dept": scope_dept}
        cogs_basis = "sales_cost"
    else:
        cogs_sql = """
            SELECT COALESCE(SUM(amount), 0) AS cogs
            FROM financial_transactions
            WHERE category = 'Cost of Goods Sold'
        """
        cogs_params = {}
        cogs_basis = "general_ledger"

    cogs = _one(cogs_sql, cogs_params).get("cogs", 0)

    opex_sql = f"""
        SELECT COALESCE(SUM(amount), 0) AS opex
        FROM financial_transactions
        WHERE transaction_type = 'Expense'
          AND category <> 'Cost of Goods Sold'{fin_filter}
    """
    opex = _one(opex_sql, params).get("opex", 0)

    # ---- balance-sheet style figures --------------------------------------
    inventory_value = _one(
        "SELECT COALESCE(SUM(i.quantity_on_hand * p.cost_price), 0) AS v "
        "FROM inventory i JOIN products p ON p.product_id = i.product_id"
    ).get("v", 0)

    active_customers = _one("SELECT COUNT(*) AS n FROM customers WHERE is_active = 1").get("n", 0)
    active_suppliers = _one("SELECT COUNT(*) AS n FROM suppliers WHERE is_active = 1").get("n", 0)

    alerts = _one(
        """
        SELECT
            COALESCE(SUM(CASE WHEN i.quantity_on_hand = 0 THEN 1 ELSE 0 END), 0) AS out_of_stock,
            COALESCE(SUM(CASE WHEN i.quantity_on_hand > 0
                               AND i.quantity_on_hand <= p.reorder_level THEN 1 ELSE 0 END), 0) AS low_stock
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        """
    )

    revenue_ex = float(lifetime.get("revenue_ex_vat", 0) or 0)
    gross_profit = revenue_ex - float(cogs)
    net_profit = gross_profit - float(opex)

    totals = {
        "revenue_ex_vat": round(revenue_ex, 2),
        "revenue_incl_vat": round(float(lifetime.get("revenue_incl_vat", 0) or 0), 2),
        "cost_of_goods_sold": round(float(cogs), 2),
        "gross_profit": round(gross_profit, 2),
        "operating_expenses": round(float(opex), 2),
        "net_profit": round(net_profit, 2),
        "gross_margin_pct": round(gross_profit / revenue_ex * 100, 1) if revenue_ex else None,
        "net_margin_pct": round(net_profit / revenue_ex * 100, 1) if revenue_ex else None,
        "orders": int(lifetime.get("orders", 0) or 0),
        "units_sold": round(float(lifetime.get("units_sold", 0) or 0), 2),
        "inventory_value": round(float(inventory_value), 2),
        "active_customers": int(active_customers),
        "active_suppliers": int(active_suppliers),
        "cogs_basis": cogs_basis,
    }

    trends = {
        "revenue": {
            "current": round(float(current.get("revenue_ex_vat", 0) or 0), 2),
            "previous_month": round(float(previous.get("revenue_ex_vat", 0) or 0), 2),
            "year_ago": round(float(year_ago_row.get("revenue_ex_vat", 0) or 0), 2),
            "mom_change_pct": _pct(float(current.get("revenue_ex_vat", 0) or 0),
                                   float(previous.get("revenue_ex_vat", 0) or 0)),
            "yoy_change_pct": _pct(float(current.get("revenue_ex_vat", 0) or 0),
                                   float(year_ago_row.get("revenue_ex_vat", 0) or 0)),
        },
        "orders": {
            "current": int(current.get("orders", 0) or 0),
            "previous_month": int(previous.get("orders", 0) or 0),
            "year_ago": int(year_ago_row.get("orders", 0) or 0),
            "mom_change_pct": _pct(int(current.get("orders", 0) or 0),
                                   int(previous.get("orders", 0) or 0)),
            "yoy_change_pct": _pct(int(current.get("orders", 0) or 0),
                                   int(year_ago_row.get("orders", 0) or 0)),
        },
    }

    return {
        "period": {
            "month": month,
            "label": month_label(month),
            "previous_month": prev_month,
            "previous_label": month_label(prev_month),
            "year_ago_month": year_ago,
            "year_ago_label": month_label(year_ago),
        },
        "totals": totals,
        "trends": trends,
        "alerts": {
            "low_stock": int(alerts.get("low_stock", 0) or 0),
            "out_of_stock": int(alerts.get("out_of_stock", 0) or 0),
        },
        "scope": "department" if scope_dept else "company",
        "currency": "ZAR",
    }
