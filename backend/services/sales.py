"""
backend/services/sales.py
-------------------------
Sales Intelligence queries (Module B).

All figures exclude cancelled/returned transactions by filtering on
status = 'Completed'. Revenue is ex-VAT unless the field name says otherwise.
"""

from sqlalchemy import text

from backend.app.extensions import db
from backend.services.kpis import _all, _one

MONTH = "substr(CAST(st.sale_date AS TEXT), 1, 7)"


def monthly_revenue(scope_dept: int | None = None) -> list[dict]:
    """
    Month-by-month revenue, orders and units for the trend chart.

    Revenue and orders come from the sales header; units come from the line
    items. They are aggregated in separate subqueries so that joining the
    line items does not multiply the invoice subtotals.
    """
    dept_hdr = " AND department_id = :dept" if scope_dept else ""
    dept_line = " AND st.department_id = :dept" if scope_dept else ""
    params = {"dept": scope_dept} if scope_dept else {}

    rows = _all(
        f"""
        SELECT
            h.month,
            h.revenue_ex_vat,
            h.revenue_incl_vat,
            h.orders,
            COALESCE(u.units_sold, 0) AS units_sold
        FROM (
            SELECT
                substr(CAST(sale_date AS TEXT), 1, 7) AS month,
                COALESCE(SUM(subtotal), 0)           AS revenue_ex_vat,
                COALESCE(SUM(total_amount), 0)       AS revenue_incl_vat,
                COUNT(*)                             AS orders
            FROM sales_transactions
            WHERE status = 'Completed'{dept_hdr}
            GROUP BY month
        ) h
        LEFT JOIN (
            SELECT
                substr(CAST(st.sale_date AS TEXT), 1, 7) AS month,
                COALESCE(SUM(si.quantity), 0)           AS units_sold
            FROM sales_items si
            JOIN sales_transactions st ON st.sale_id = si.sale_id
            WHERE st.status = 'Completed'{dept_line}
            GROUP BY month
        ) u ON u.month = h.month
        ORDER BY h.month
        """,
        params,
    )
    for r in rows:
        r["revenue_ex_vat"] = round(float(r["revenue_ex_vat"] or 0), 2)
        r["revenue_incl_vat"] = round(float(r["revenue_incl_vat"] or 0), 2)
        r["orders"] = int(r["orders"] or 0)
        r["units_sold"] = round(float(r["units_sold"] or 0), 2)
    return rows


def by_category(scope_dept: int | None = None) -> list[dict]:
    """Revenue and units per product category (doughnut / bar chart)."""
    dept = " AND st.department_id = :dept" if scope_dept else ""
    params = {"dept": scope_dept} if scope_dept else {}
    rows = _all(
        f"""
        SELECT
            pc.category_name                        AS category,
            COALESCE(SUM(si.quantity), 0)           AS units_sold,
            COALESCE(SUM(si.line_total), 0)         AS revenue,
            COUNT(DISTINCT st.sale_id)              AS orders
        FROM sales_items si
        JOIN sales_transactions st ON st.sale_id = si.sale_id
        JOIN products p             ON p.product_id = si.product_id
        JOIN product_categories pc  ON pc.category_id = p.category_id
        WHERE st.status = 'Completed'{dept}
        GROUP BY pc.category_id, pc.category_name
        ORDER BY revenue DESC
        """,
        params,
    )
    for r in rows:
        r["revenue"] = round(float(r["revenue"] or 0), 2)
        r["units_sold"] = round(float(r["units_sold"] or 0), 2)
        r["orders"] = int(r["orders"] or 0)
    return rows


def top_products(limit: int = 10, order: str = "desc", scope_dept: int | None = None) -> list[dict]:
    """
    Best (order='desc') or worst (order='asc') sellers by revenue.

    Products with no sales are included at the bottom of the 'asc' list so the
    under-performer report is complete.
    """
    dept = " AND st.department_id = :dept" if scope_dept else ""
    params = {"dept": scope_dept} if scope_dept else {}
    direction = "ASC" if order.lower() == "asc" else "DESC"

    rows = _all(
        f"""
        SELECT
            p.sku,
            p.product_name,
            pc.category_name                    AS category,
            COALESCE(SUM(si.quantity), 0)       AS units_sold,
            COALESCE(SUM(si.line_total), 0)     AS revenue,
            COALESCE(SUM(si.quantity * p.cost_price), 0) AS cost,
            COUNT(DISTINCT si.sale_id)          AS orders
        FROM products p
        JOIN product_categories pc ON pc.category_id = p.category_id
        LEFT JOIN sales_items si       ON si.product_id = p.product_id
        LEFT JOIN sales_transactions st ON st.sale_id = si.sale_id
                                        AND st.status = 'Completed'{dept}
        GROUP BY p.product_id, p.sku, p.product_name, pc.category_name
        ORDER BY revenue {direction}, p.product_name
        LIMIT :limit
        """,
        {**params, "limit": limit},
    )

    for r in rows:
        revenue = float(r["revenue"] or 0)
        cost = float(r["cost"] or 0)
        r["revenue"] = round(revenue, 2)
        r["cost"] = round(cost, 2)
        r["gross_profit"] = round(revenue - cost, 2)
        r["margin_pct"] = round((revenue - cost) / revenue * 100, 1) if revenue else None
        r["units_sold"] = round(float(r["units_sold"] or 0), 2)
        r["orders"] = int(r["orders"] or 0)
    return rows


def by_customer(limit: int = 10, scope_dept: int | None = None) -> list[dict]:
    """Top customers by revenue (customer profitability view)."""
    dept = " AND st.department_id = :dept" if scope_dept else ""
    params = {"dept": scope_dept} if scope_dept else {}
    rows = _all(
        f"""
        SELECT
            c.customer_code,
            c.customer_name,
            c.customer_type,
            c.province,
            COUNT(st.sale_id)                   AS orders,
            COALESCE(SUM(st.subtotal), 0)       AS revenue
        FROM customers c
        JOIN sales_transactions st ON st.customer_id = c.customer_id
        WHERE st.status = 'Completed'{dept}
        GROUP BY c.customer_id, c.customer_code, c.customer_name, c.customer_type, c.province
        ORDER BY revenue DESC
        LIMIT :limit
        """,
        {**params, "limit": limit},
    )
    for r in rows:
        r["revenue"] = round(float(r["revenue"] or 0), 2)
        r["orders"] = int(r["orders"] or 0)
    return rows


def by_status() -> list[dict]:
    """Order status distribution (Completed / Pending / Cancelled / Returned)."""
    rows = _all(
        """
        SELECT status, COUNT(*) AS orders, COALESCE(SUM(total_amount), 0) AS value
        FROM sales_transactions
        GROUP BY status
        ORDER BY orders DESC
        """
    )
    for r in rows:
        r["orders"] = int(r["orders"] or 0)
        r["value"] = round(float(r["value"] or 0), 2)
    return rows
