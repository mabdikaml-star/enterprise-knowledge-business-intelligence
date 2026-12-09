"""
backend/services/inventory.py
---------------------------
Inventory Intelligence queries (Module C).

Stock status is computed with the same rule as the Phase 2 view
`v_inventory_status`:
    quantity = 0                          -> Out of Stock
    0 < quantity <= reorder_level         -> Low Stock
    otherwise                             -> In Stock
"""

from sqlalchemy import text

from backend.app.extensions import db
from backend.services.kpis import _all, _one

STATUS_CASE = """
    CASE
        WHEN i.quantity_on_hand = 0 THEN 'Out of Stock'
        WHEN i.quantity_on_hand <= p.reorder_level THEN 'Low Stock'
        ELSE 'In Stock'
    END
"""


def summary() -> dict:
    """Counts and valuation for the inventory KPI cards."""
    row = _one(
        """
        SELECT
            COUNT(*)                                                        AS total_lines,
            COALESCE(SUM(CASE WHEN i.quantity_on_hand = 0 THEN 1 ELSE 0 END), 0) AS out_of_stock,
            COALESCE(SUM(CASE WHEN i.quantity_on_hand > 0
                               AND i.quantity_on_hand <= p.reorder_level THEN 1 ELSE 0 END), 0) AS low_stock,
            COALESCE(SUM(CASE WHEN i.quantity_on_hand > p.reorder_level THEN 1 ELSE 0 END), 0) AS in_stock,
            COALESCE(SUM(i.quantity_on_hand * p.cost_price), 0)                 AS stock_at_cost,
            COALESCE(SUM(i.quantity_on_hand * p.unit_price), 0)                AS stock_at_retail
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        """
    )
    return {
        "total_lines": int(row.get("total_lines", 0) or 0),
        "in_stock": int(row.get("in_stock", 0) or 0),
        "low_stock": int(row.get("low_stock", 0) or 0),
        "out_of_stock": int(row.get("out_of_stock", 0) or 0),
        "stock_at_cost": round(float(row.get("stock_at_cost", 0) or 0), 2),
        "stock_at_retail": round(float(row.get("stock_at_retail", 0) or 0), 2),
        "warehouses": [
            {"warehouse": w, "lines": n, "units": round(float(q or 0), 2)}
            for w, n, q in db.session.execute(text(
                "SELECT warehouse_location, COUNT(*), SUM(quantity_on_hand) "
                "FROM inventory GROUP BY warehouse_location ORDER BY warehouse_location"
            )).all()
        ],
    }


def alerts() -> list[dict]:
    """Products that are out of stock or below their reorder level."""
    rows = _all(
        f"""
        SELECT
            p.sku,
            p.product_name,
            pc.category_name          AS category,
            i.warehouse_location      AS warehouse,
            i.quantity_on_hand        AS quantity_on_hand,
            i.quantity_reserved       AS quantity_reserved,
            p.reorder_level,
            p.reorder_quantity,
            p.unit_price,
            {STATUS_CASE}              AS status
        FROM inventory i
        JOIN products p            ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE i.quantity_on_hand <= p.reorder_level
        ORDER BY
            CASE WHEN i.quantity_on_hand = 0 THEN 0 ELSE 1 END,
            p.product_name
        """
    )
    for r in rows:
        r["quantity_on_hand"] = round(float(r["quantity_on_hand"] or 0), 2)
        r["quantity_reserved"] = round(float(r["quantity_reserved"] or 0), 2)
        r["reorder_level"] = float(r["reorder_level"] or 0)
        r["reorder_quantity"] = float(r["reorder_quantity"] or 0)
        r["unit_price"] = round(float(r["unit_price"] or 0), 2)
        r["shortfall"] = round(max(0.0, float(r["reorder_level"]) - float(r["quantity_on_hand"])), 2)
    return rows


def stock_levels(warehouse: str | None = None, status: str | None = None, limit: int = 200) -> list[dict]:
    """Full stock listing, optionally filtered by warehouse and status."""
    clauses = []
    params: dict = {"limit": limit}
    if warehouse:
        clauses.append("i.warehouse_location = :warehouse")
        params["warehouse"] = warehouse
    if status:
        clauses.append(f"{STATUS_CASE} = :status")
        params["status"] = status

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    rows = _all(
        f"""
        SELECT
            p.sku, p.product_name, pc.category_name AS category,
            i.warehouse_location AS warehouse,
            i.quantity_on_hand, i.quantity_reserved,
            p.reorder_level, p.reorder_quantity, p.unit_price,
            {STATUS_CASE} AS status
        FROM inventory i
        JOIN products p            ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        {where}
        ORDER BY p.product_name, i.warehouse_location
        LIMIT :limit
        """,
        params,
    )
    for r in rows:
        r["quantity_on_hand"] = round(float(r["quantity_on_hand"] or 0), 2)
        r["unit_price"] = round(float(r["unit_price"] or 0), 2)
        r["stock_value"] = round(float(r["quantity_on_hand"]) * float(r["unit_price"]), 2)
    return rows


def by_warehouse() -> list[dict]:
    """Units and value per warehouse (map / bar chart)."""
    rows = _all(
        """
        SELECT
            i.warehouse_location AS warehouse,
            COUNT(*)              AS lines,
            COALESCE(SUM(i.quantity_on_hand), 0) AS units,
            COALESCE(SUM(i.quantity_on_hand * p.cost_price), 0) AS value_at_cost
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        GROUP BY i.warehouse_location
        ORDER BY i.warehouse_location
        """
    )
    for r in rows:
        r["lines"] = int(r["lines"] or 0)
        r["units"] = round(float(r["units"] or 0), 2)
        r["value_at_cost"] = round(float(r["value_at_cost"] or 0), 2)
    return rows
