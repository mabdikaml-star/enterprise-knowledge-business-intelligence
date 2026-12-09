"""
backend/services/suppliers.py
-----------------------------
Supplier Intelligence queries (Module D).

On-time performance is calculated from the purchase orders themselves, so the
scorecard reflects actual delivery behaviour rather than the static
`reliability_score` column (which is compared against it as a sanity check).
"""

from backend.services.kpis import _all


def performance() -> list[dict]:
    """Supplier scorecard: spend, order count, on-time delivery and average order value."""
    rows = _all(
        """
        SELECT
            s.supplier_code,
            s.supplier_name,
            s.category,
            s.province,
            s.reliability_score,
            COUNT(po.purchase_order_id)                       AS orders,
            COALESCE(SUM(po.total_amount), 0)                 AS total_spend,
            COALESCE(AVG(po.total_amount), 0)                 AS avg_order_value,
            COALESCE(SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END), 0) AS received,
            COALESCE(SUM(CASE WHEN po.status = 'Received'
                               AND po.actual_delivery_date <= po.expected_delivery_date
                              THEN 1 ELSE 0 END), 0)          AS on_time,
            COALESCE(SUM(CASE WHEN po.status = 'Received'
                               AND po.actual_delivery_date > po.expected_delivery_date
                              THEN 1 ELSE 0 END), 0)          AS late,
            COALESCE(SUM(CASE WHEN po.status = 'Pending' THEN 1 ELSE 0 END), 0)  AS pending,
            COALESCE(SUM(CASE WHEN po.status = 'Cancelled' THEN 1 ELSE 0 END), 0) AS cancelled
        FROM suppliers s
        LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
        GROUP BY s.supplier_id, s.supplier_code, s.supplier_name, s.category,
                 s.province, s.reliability_score
        ORDER BY total_spend DESC
        """
    )

    for r in rows:
        received = int(r["received"] or 0)
        on_time = int(r["on_time"] or 0)
        r["orders"] = int(r["orders"] or 0)
        r["received"] = received
        r["on_time"] = on_time
        r["late"] = int(r["late"] or 0)
        r["pending"] = int(r["pending"] or 0)
        r["cancelled"] = int(r["cancelled"] or 0)
        r["total_spend"] = round(float(r["total_spend"] or 0), 2)
        r["avg_order_value"] = round(float(r["avg_order_value"] or 0), 2)
        r["reliability_score"] = float(r["reliability_score"]) if r["reliability_score"] is not None else None
        r["on_time_pct"] = round(on_time / received * 100, 1) if received else None
        # Flag a gap between claimed reliability and observed performance
        if received and r["reliability_score"] is not None:
            r["score_gap"] = round(float(r["reliability_score"]) - (on_time / received * 100), 1)
        else:
            r["score_gap"] = None
    return rows


def spend_by_category() -> list[dict]:
    """Total spend grouped by supplier category (e.g. Beverages, Grocery)."""
    rows = _all(
        """
        SELECT
            COALESCE(s.category, 'Uncategorised') AS category,
            COUNT(DISTINCT s.supplier_id)          AS suppliers,
            COUNT(po.purchase_order_id)            AS orders,
            COALESCE(SUM(po.total_amount), 0)      AS total_spend
        FROM suppliers s
        LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
        GROUP BY COALESCE(s.category, 'Uncategorised')
        ORDER BY total_spend DESC
        """
    )
    for r in rows:
        r["suppliers"] = int(r["suppliers"] or 0)
        r["orders"] = int(r["orders"] or 0)
        r["total_spend"] = round(float(r["total_spend"] or 0), 2)
    return rows
