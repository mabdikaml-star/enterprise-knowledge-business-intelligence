"""
backend/services/dss.py
------------------------
Decision Support System (Module G).

The DSS is deliberately **rule-based and transparent**: every recommendation is
produced by a named rule, carries the evidence that triggered it, states what
should happen next, and links to the dashboard where the underlying numbers can
be checked. Nothing here is a black box — a reviewer can read `RULES` and know
exactly how each insight was derived.

Severity
--------
critical  act this week (stock-out, overspend, margin collapse)
warning   act this month (low stock, supplier reliability, budget drift)
info      awareness only (concentration, retention, data quality)
"""

from __future__ import annotations

from sqlalchemy import text

from backend.app.extensions import db
from backend.services.kpis import _all, _one, latest_trading_month

# Thresholds are module-level so they can be tuned (and tested) in one place.
THRESHOLDS = {
    "stockout_days_of_cover": 0,        # any zero-stock line with sales is critical
    "low_stock_cover_days": 21,         # less than three weeks of cover
    "overstock_cover_days": 120,        # more than four months of cover
    "supplier_gap_points": 10,          # declared reliability minus observed, in points
    "margin_gap_points": 5,             # category margin below company average
    "budget_overspend_pct": 10,         # actual vs budget
    "revenue_decline_pct": -10,         # month-on-month revenue change
    "retention_days": 90,               # documents approaching disposal
    "concentration_pct": 25,            # share of revenue in the top 10 products
}


def _run(sql: str, params: dict | None = None):
    return db.session.execute(text(sql), params or {})


def _money(value) -> float:
    return round(float(value or 0), 2)


def _pct(value) -> float:
    return round(float(value or 0), 1)


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------
def _rule_stockouts() -> list[dict]:
    """Products with no stock on hand that are still being sold."""
    rows = _all(
        """
        SELECT p.product_id, p.sku, p.product_name, pc.category_name,
               i.quantity_on_hand, p.reorder_level, p.unit_price,
               (SELECT COALESCE(SUM(si.quantity), 0) FROM sales_items si
                 JOIN sales_transactions st ON st.sale_id = si.sale_id
                WHERE si.product_id = p.product_id AND st.status = 'Completed'
                  AND substr(CAST(st.sale_date AS TEXT), 1, 7) >= :since) AS units_sold_90d
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE i.quantity_on_hand = 0
        ORDER BY units_sold_90d DESC
        """,
        {"since": _since_month(3)},
    )
    return [
        {
            "rule": "stockout_risk",
            "severity": "critical",
            "title": f"{r['product_name']} is out of stock",
            "evidence": [
                {"metric": "Units on hand", "value": "0"},
                {"metric": "Reorder level", "value": str(r["reorder_level"])},
                {"metric": "Units sold (last 3 months)", "value": str(int(r["units_sold_90d"] or 0))},
                {"metric": "Category", "value": r["category_name"]},
            ],
            "recommended_action": (
                "Raise an emergency purchase order with the supplier and, if the "
                "lead time exceeds a week, flag the line as unavailable on the "
                "sales floor so customers are not promised stock that does not exist."
            ),
            "module": "Inventory Intelligence",
            "link": "/inventory",
            "ref": f"SKU {r['sku']}",
            "impact": f"{int(r['units_sold_90d'] or 0)} units of recent demand at risk",
        }
        for r in rows
    ]


def _rule_low_stock() -> list[dict]:
    """Lines at or below their reorder level with fewer than three weeks of cover."""
    rows = _all(
        """
        SELECT p.product_id, p.sku, p.product_name, pc.category_name,
               i.quantity_on_hand, p.reorder_level, p.unit_price, p.cost_price,
               (SELECT COALESCE(SUM(si.quantity), 0) FROM sales_items si
                 JOIN sales_transactions st ON st.sale_id = si.sale_id
                WHERE si.product_id = p.product_id AND st.status = 'Completed'
                  AND substr(CAST(st.sale_date AS TEXT), 1, 7) >= :since) AS units_sold_90d
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE i.quantity_on_hand > 0 AND i.quantity_on_hand <= p.reorder_level
        ORDER BY (i.quantity_on_hand * 1.0 / NULLIF(p.reorder_level, 0)) ASC
        """
        ,
        {"since": _since_month(3)},
    )
    findings = []
    for r in rows:
        sold = int(r["units_sold_90d"] or 0)
        weekly_demand = max(sold / 12.0, 0.1)
        cover_days = round(float(r["quantity_on_hand"]) / (weekly_demand / 7.0), 1)
        findings.append({
            "rule": "low_stock",
            "severity": "warning" if cover_days > THRESHOLDS["low_stock_cover_days"] else "critical",
            "title": f"{r['product_name']} is close to its reorder point",
            "evidence": [
                {"metric": "Units on hand", "value": str(int(r["quantity_on_hand"]))},
                {"metric": "Reorder level", "value": str(r["reorder_level"])},
                {"metric": "Estimated days of cover", "value": f"{cover_days}"},
                {"metric": "Units sold (last 3 months)", "value": str(sold)},
            ],
            "recommended_action": (
                "Include this line in the next purchase order. Reorder quantity should "
                "cover at least four weeks of demand plus the supplier lead time."
            ),
            "module": "Inventory Intelligence",
            "link": "/inventory",
            "ref": f"SKU {r['sku']}",
            "impact": f"About {cover_days} days of cover remaining",
        })
    return findings


def _rule_overstock() -> list[dict]:
    """Slow-moving stock tying up working capital."""
    rows = _all(
        """
        SELECT p.product_id, p.sku, p.product_name, pc.category_name,
               i.quantity_on_hand, p.unit_price, p.cost_price,
               (SELECT COALESCE(SUM(si.quantity), 0) FROM sales_items si
                 JOIN sales_transactions st ON st.sale_id = si.sale_id
                WHERE si.product_id = p.product_id AND st.status = 'Completed'
                  AND substr(CAST(st.sale_date AS TEXT), 1, 7) >= :since) AS units_sold_90d
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE i.quantity_on_hand > p.reorder_level
        ORDER BY i.quantity_on_hand * p.cost_price DESC
        """,
        {"since": _since_month(3)},
    )
    findings = []
    for r in rows[:12]:
        sold = int(r["units_sold_90d"] or 0)
        if sold == 0:
            cover = None
        else:
            cover = round(float(r["quantity_on_hand"]) / ((sold / 90.0) or 0.01), 1)
        if cover is not None and cover < THRESHOLDS["overstock_cover_days"]:
            continue
        value = _money(float(r["quantity_on_hand"]) * float(r["cost_price"] or 0))
        findings.append({
            "rule": "overstock",
            "severity": "warning" if value >= 50_000 else "info",
            "title": f"{r['product_name']} is overstocked",
            "evidence": [
                {"metric": "Units on hand", "value": str(int(r["quantity_on_hand"]))},
                {"metric": "Estimated days of cover", "value": "no recent sales" if cover is None else str(cover)},
                {"metric": "Stock at cost", "value": f"R {value:,.2f}"},
                {"metric": "Units sold (last 3 months)", "value": str(sold)},
            ],
            "recommended_action": (
                "Pause replenishment, consider a price promotion or bundle, and review "
                "whether the reorder level for this line is set too high."
            ),
            "module": "Inventory Intelligence",
            "link": "/inventory",
            "ref": f"SKU {r['sku']}",
            "impact": f"R {value:,.0f} of working capital held",
        })
    return findings


def _rule_supplier_gaps() -> list[dict]:
    """Suppliers performing materially worse than their declared reliability."""
    rows = _all(
        """
        SELECT s.supplier_id, s.supplier_name, s.category, s.reliability_score,
               COUNT(po.purchase_order_id) AS orders,
               COALESCE(SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END), 0) AS received,
               COALESCE(SUM(CASE WHEN po.status = 'Received'
                                 AND po.actual_delivery_date <= po.expected_delivery_date
                                THEN 1 ELSE 0 END), 0) AS on_time,
               COALESCE(SUM(po.total_amount), 0) AS spend
        FROM suppliers s
        LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
        GROUP BY s.supplier_id, s.supplier_name, s.category, s.reliability_score
        HAVING received > 0
        """
    )
    findings = []
    for r in rows:
        received = int(r["received"] or 0)
        on_time = int(r["on_time"] or 0)
        observed = (on_time / received * 100.0) if received else 0.0
        gap = float(r["reliability_score"] or 0) - observed
        if gap >= THRESHOLDS["supplier_gap_points"]:
            findings.append({
                "rule": "supplier_reliability_gap",
                "severity": "warning" if gap < 25 else "critical",
                "title": f"{r['supplier_name']} is delivering below its stated reliability",
                "evidence": [
                    {"metric": "Declared reliability score", "value": f"{_pct(r['reliability_score'])}%"},
                    {"metric": "Observed on-time delivery", "value": f"{_pct(observed)}%"},
                    {"metric": "Reliability gap", "value": f"{_pct(gap)} points"},
                    {"metric": "Received orders", "value": str(received)},
                    {"metric": "Total spend", "value": f"R {float(r['spend'] or 0):,.0f}"},
                ],
                "recommended_action": (
                    "Raise the delivery record with the supplier, agree a corrective "
                    "action with dates, and qualify a secondary supplier for this category."
                ),
                "module": "Supplier Intelligence",
                "link": "/suppliers",
                "ref": r["category"] or "Supplier",
                "impact": f"{received - on_time} late deliveries out of {received}",
            })
    return findings


def _rule_margin_pressure() -> list[dict]:
    """Categories earning materially less than the company average."""
    company = _one(
        """
        SELECT COALESCE(SUM(si.line_total), 0) AS revenue,
               COALESCE(SUM(si.quantity * p.cost_price), 0) AS cost
        FROM sales_items si
        JOIN sales_transactions st ON st.sale_id = si.sale_id
        JOIN products p ON p.product_id = si.product_id
        WHERE st.status = 'Completed'
        """
    )
    revenue = float(company.get("revenue") or 0)
    cost = float(company.get("cost") or 0)
    company_margin = ((revenue - cost) / revenue * 100.0) if revenue else 0.0

    rows = _all(
        """
        SELECT pc.category_name,
               COALESCE(SUM(si.line_total), 0) AS revenue,
               COALESCE(SUM(si.quantity * p.cost_price), 0) AS cost
        FROM sales_items si
        JOIN sales_transactions st ON st.sale_id = si.sale_id
        JOIN products p ON p.product_id = si.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE st.status = 'Completed'
        GROUP BY pc.category_name
        ORDER BY revenue DESC
        """
    )
    findings = []
    for r in rows:
        rev = float(r["revenue"] or 0)
        cst = float(r["cost"] or 0)
        margin = ((rev - cst) / rev * 100.0) if rev else 0.0
        gap = company_margin - margin
        if gap >= THRESHOLDS["margin_gap_points"]:
            findings.append({
                "rule": "margin_pressure",
                "severity": "warning" if gap < 10 else "critical",
                "title": f"{r['category_name']} margin is {gap:.1f} points below the company average",
                "evidence": [
                    {"metric": "Category revenue (ex-VAT)", "value": f"R {rev:,.0f}"},
                    {"metric": "Category gross margin", "value": f"{margin:.1f}%"},
                    {"metric": "Company gross margin", "value": f"{company_margin:.1f}%"},
                    {"metric": "Margin gap", "value": f"{gap:.1f} points"},
                ],
                "recommended_action": (
                    "Review supplier costs and discount depth for this category before "
                    "changing list prices — a cost increase is often the real cause."
                ),
                "module": "Sales Intelligence",
                "link": "/sales",
                "ref": r["category_name"],
                "impact": f"R {rev * gap / 100:,.0f} of gross profit at stake",
            })
    return findings


def _rule_budget_variance() -> list[dict]:
    """Departments spending more than 10% over budget in the latest budgeted month."""
    latest = _one(
        "SELECT budget_year AS y, budget_month AS m FROM budgets "
        "ORDER BY budget_year DESC, budget_month DESC LIMIT 1"
    )
    if not latest:
        return []
    year, month = int(latest["y"]), int(latest["m"])
    period = f"{year:04d}-{month:02d}"

    rows = _all(
        """
        SELECT b.budget_id, b.department_id, dp.department_name, b.category,
               b.budgeted_amount,
               COALESCE(SUM(CASE WHEN ft.transaction_type = 'Expense'
                                  AND ft.category = b.category
                                  AND substr(CAST(ft.transaction_date AS TEXT), 1, 7) = :period
                                 THEN ft.amount ELSE 0 END), 0) AS actual
        FROM budgets b
        JOIN departments dp ON dp.department_id = b.department_id
        LEFT JOIN financial_transactions ft
               ON ft.department_id = b.department_id AND ft.category = b.category
        WHERE b.budget_year = :year AND b.budget_month = :month
        GROUP BY b.budget_id
        HAVING actual > 0
        ORDER BY (actual - b.budgeted_amount) DESC
        """,
        {"period": period, "year": year, "month": month},
    )
    findings = []
    for r in rows:
        budget = float(r["budgeted_amount"] or 0)
        actual = float(r["actual"] or 0)
        if budget <= 0:
            continue
        variance = (actual - budget) / budget * 100.0
        if variance > THRESHOLDS["budget_overspend_pct"]:
            findings.append({
                "rule": "budget_overspend",
                "severity": "critical" if variance > 25 else "warning",
                "title": f"{r['department_name']} is {variance:.0f}% over budget on {r['category']}",
                "evidence": [
                    {"metric": "Budget", "value": f"R {budget:,.0f}"},
                    {"metric": "Actual", "value": f"R {actual:,.0f}"},
                    {"metric": "Variance", "value": f"R {actual - budget:,.0f} ({variance:.1f}%)"},
                    {"metric": "Period", "value": period},
                ],
                "recommended_action": (
                    "Require a written explanation from the department and either revise the "
                    "budget with a documented motivation or freeze discretionary spend."
                ),
                "module": "Financial Intelligence",
                "link": "/financial",
                "ref": r["category"],
                "impact": f"R {actual - budget:,.0f} over budget",
            })
    return findings[:6]


def _rule_revenue_decline() -> list[dict]:
    """Month-on-month revenue decline beyond the threshold."""
    month = latest_trading_month()
    if not month:
        return []
    from backend.utils.formatting import shift_month

    previous = shift_month(month, -1)
    rows = _all(
        """
        SELECT substr(CAST(sale_date AS TEXT), 1, 7) AS month,
               COALESCE(SUM(subtotal), 0) AS revenue
        FROM sales_transactions
        WHERE status = 'Completed'
          AND substr(CAST(sale_date AS TEXT), 1, 7) IN (:m, :p)
        GROUP BY month
        """,
        {"m": month, "p": previous},
    )
    by_month = {r["month"]: float(r["revenue"] or 0) for r in rows}
    current = by_month.get(month)
    prior = by_month.get(previous)
    if not current or not prior:
        return []
    change = (current - prior) / prior * 100.0
    if change <= THRESHOLDS["revenue_decline_pct"]:
        return [{
            "rule": "revenue_decline",
            "severity": "warning",
            "title": f"Revenue fell {abs(change):.1f}% in {month}",
            "evidence": [
                {"metric": "Revenue this month", "value": f"R {current:,.0f}"},
                {"metric": "Revenue previous month", "value": f"R {prior:,.0f}"},
                {"metric": "Change", "value": f"{change:.1f}%"},
            ],
            "recommended_action": (
                "Check whether the decline is concentrated in a category, customer or "
                "region before treating it as a market trend — a single lost account can "
                "explain a month."
            ),
            "module": "Sales Intelligence",
            "link": "/sales",
            "ref": month,
            "impact": f"R {abs(current - prior):,.0f} lower than the previous month",
        }]
    return []


def _rule_concentration() -> list[dict]:
    """Revenue concentration in a small number of products."""
    row = _one(
        """
        WITH ranked AS (
            SELECT p.product_id, p.product_name,
                   SUM(si.line_total) AS revenue
            FROM sales_items si
            JOIN sales_transactions st ON st.sale_id = si.sale_id
            JOIN products p ON p.product_id = si.product_id
            WHERE st.status = 'Completed'
            GROUP BY p.product_id, p.product_name
        )
        SELECT
            (SELECT COALESCE(SUM(revenue), 0) FROM ranked
              WHERE product_id IN (SELECT product_id FROM ranked ORDER BY revenue DESC LIMIT 10)) AS top10,
            (SELECT COALESCE(SUM(revenue), 0) FROM ranked) AS total
        """
    )
    total = float(row.get("total") or 0)
    top10 = float(row.get("top10") or 0)
    if not total:
        return []
    share = top10 / total * 100.0
    if share < THRESHOLDS["concentration_pct"]:
        return []
    return [{
        "rule": "revenue_concentration",
        "severity": "info",
        "title": f"The top 10 products generate {share:.0f}% of revenue",
        "evidence": [
            {"metric": "Top 10 product revenue", "value": f"R {top10:,.0f}"},
            {"metric": "Total revenue", "value": f"R {total:,.0f}"},
            {"metric": "Share of revenue", "value": f"{share:.1f}%"},
        ],
        "recommended_action": (
            "Concentration is normal in wholesale, but it is a risk: protect the top "
            "lines with dual sourcing and prioritise them in stock planning."
        ),
        "module": "Sales Intelligence",
        "link": "/sales",
        "ref": "Top 10 products",
        "impact": "Supply disruption in these lines would hit revenue hardest",
    }]


def _rule_retention() -> list[dict]:
    """Documents approaching their retention date."""
    rows = _all(
        """
        SELECT document_id, document_number, title, retention_until, access_level
        FROM documents
        WHERE retention_until IS NOT NULL
          AND retention_until <= date('now', :days)
        ORDER BY retention_until ASC
        LIMIT 8
        """,
        {"days": f"+{THRESHOLDS['retention_days']} days"},
    )
    return [
        {
            "rule": "retention_review",
            "severity": "info",
            "title": f"{r['title']} is due for retention review",
            "evidence": [
                {"metric": "Document number", "value": r["document_number"]},
                {"metric": "Retention until", "value": str(r["retention_until"])},
                {"metric": "Access level", "value": r["access_level"]},
            ],
            "recommended_action": (
                "Confirm whether the document must be retained for legal reasons, "
                "archived, or securely disposed of — and record the decision."
            ),
            "module": "Knowledge Portal",
            "link": "/knowledge",
            "ref": r["document_number"],
            "impact": "POPIA accountability: disposal decisions must be documented",
        }
        for r in rows
    ]


def _rule_data_quality() -> list[dict]:
    """Flag any automated quality check that is not clean."""
    checks = [
        ("Sales with a valid status", "SELECT COUNT(*) AS bad FROM sales_transactions "
         "WHERE status NOT IN ('Completed','Pending','Cancelled','Returned')"),
        ("Sales where total = subtotal + VAT", "SELECT COUNT(*) AS bad FROM sales_transactions "
         "WHERE ABS(total_amount - (subtotal + vat_amount)) > 0.02"),
        ("Products priced at or above cost", "SELECT COUNT(*) AS bad FROM sales_items si "
         "JOIN products p ON p.product_id = si.product_id WHERE si.unit_price < p.cost_price"),
    ]
    findings = []
    for label, sql in checks:
        bad = int(_one(sql).get("bad") or 0)
        if bad:
            findings.append({
                "rule": "data_quality",
                "severity": "warning",
                "title": f"Data quality check failed: {label}",
                "evidence": [{"metric": "Rows failing the check", "value": str(bad)}],
                "recommended_action": (
                    "Correct the source records before using them in a decision — a "
                    "report built on failed checks is not evidence."
                ),
                "module": "Reports Centre",
                "link": "/reports",
                "ref": "Automated quality check",
                "impact": f"{bad} rows need correction",
            })
    return findings


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
RULES = {
    "stockout_risk": {
        "name": "Stock-out risk",
        "description": "Any product with zero stock on hand. Severity: critical.",
        "module": "Inventory Intelligence",
    },
    "low_stock": {
        "name": "Reorder point reached",
        "description": "Stock at or below the reorder level, ranked by estimated days of cover.",
        "module": "Inventory Intelligence",
    },
    "overstock": {
        "name": "Excess stock",
        "description": "More than 120 days of cover, or no sales in the last three months.",
        "module": "Inventory Intelligence",
    },
    "supplier_reliability_gap": {
        "name": "Supplier reliability gap",
        "description": "Declared reliability score minus observed on-time delivery, in points.",
        "module": "Supplier Intelligence",
    },
    "margin_pressure": {
        "name": "Margin pressure",
        "description": "Category gross margin more than 5 points below the company average.",
        "module": "Sales Intelligence",
    },
    "budget_overspend": {
        "name": "Budget overspend",
        "description": "Department spending more than 10% above the budgeted amount.",
        "module": "Financial Intelligence",
    },
    "revenue_decline": {
        "name": "Revenue decline",
        "description": "Month-on-month revenue fall greater than 10%.",
        "module": "Sales Intelligence",
    },
    "revenue_concentration": {
        "name": "Revenue concentration",
        "description": "Top 10 products account for more than 25% of revenue.",
        "module": "Sales Intelligence",
    },
    "retention_review": {
        "name": "Retention review",
        "description": "Documents reaching their retention date within 90 days.",
        "module": "Knowledge Portal",
    },
    "data_quality": {
        "name": "Data quality exception",
        "description": "An automated completeness, validity or consistency check failed.",
        "module": "Reports Centre",
    },
}

SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}


def _since_month(months_back: int) -> str:
    """First month of a trailing window, in YYYY-MM form."""
    month = latest_trading_month()
    if not month:
        return "0000-00"
    from backend.utils.formatting import shift_month
    return shift_month(month, -months_back)


def recommendations(scope_dept: int | None = None) -> dict:
    """
    Run every rule and return a prioritised list.

    `scope_dept` is reserved for department-scoped views; inventory, supplier
    and budget rules are company-wide by nature and are only narrowed where the
    underlying data carries a department.
    """
    generators = [
        _rule_stockouts,
        _rule_low_stock,
        _rule_overstock,
        _rule_supplier_gaps,
        _rule_margin_pressure,
        _rule_budget_variance,
        _rule_revenue_decline,
        _rule_concentration,
        _rule_retention,
        _rule_data_quality,
    ]

    items: list[dict] = []
    for generate in generators:
        try:
            items.extend(generate())
        except Exception as exc:  # one failing rule must not take the page down
            items.append({
                "rule": "rule_error",
                "severity": "warning",
                "title": f"Rule {generate.__name__} could not run",
                "evidence": [{"metric": "Error", "value": str(exc)[:200]}],
                "recommended_action": "Check the application logs and the underlying query.",
                "module": "Decision Support",
                "link": "/dss",
                "ref": "System",
                "impact": "Recommendations from this rule are missing",
            })

    items.sort(key=lambda i: (SEVERITY_ORDER.get(i["severity"], 3), i["title"]))
    counts = {"critical": 0, "warning": 0, "info": 0}
    for item in items:
        counts[item["severity"]] = counts.get(item["severity"], 0) + 1

    month = latest_trading_month()
    return {
        "period": month,
        "generated_at": None,
        "counts": counts,
        "total": len(items),
        "items": items,
        "rules": [
            {"id": key, **value} for key, value in RULES.items()
        ],
        "thresholds": THRESHOLDS,
    }


def rule_definitions() -> list[dict]:
    return [{"id": key, **value} for key, value in RULES.items()]
