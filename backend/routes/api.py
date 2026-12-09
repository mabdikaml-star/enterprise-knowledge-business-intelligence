"""
backend/routes/api.py
---------------------
JSON API for the EKBI frontend and for Power BI / analytics exports.

Authentication
--------------
Every endpoint except `/api/health` requires an authenticated session cookie.
Role rules follow the Phase 1 permission matrix:

* Administrator / Management / Analyst — full company-wide data
* Department Employee — own-department sales & finance, read-only operations
* Administrator only — user management and the full audit log

Response envelope
-----------------
    {"success": true,  "data": {...}, "generated_at": "2026-12-09T10:00:00Z"}
    {"success": false, "error": {"code": "FORBIDDEN", "message": "..."}}
"""

from flask import Blueprint, request
from flask_login import current_user

from backend.app.extensions import db
from backend.models import AuditLog, User
from backend.services import finance, inventory, kpis, sales, suppliers
from backend.utils.auth import (
    OPERATIONAL_ROLES,
    admin_required,
    analyst_required,
    department_scope,
    role_required,
)
from backend.utils.responses import api_error, api_ok

api_bp = Blueprint("api", __name__, url_prefix="/api")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _int_param(name: str, default: int, low: int = 1, high: int = 100) -> int:
    """Read an integer query parameter and clamp it to a safe range."""
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"'{name}' must be an integer.")
    return max(low, min(high, value))


def _iso(value) -> str | None:
    """Normalise a timestamp to ISO text (SQLite returns strings, PG returns datetimes)."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return value.isoformat()


@api_bp.errorhandler(ValueError)
def _handle_value_error(error):
    return api_error(400, "BAD_REQUEST", str(error))


# ---------------------------------------------------------------------------
# Public
# ---------------------------------------------------------------------------
@api_bp.get("/health")
def health():
    """Unauthenticated liveness check — also reports row counts for diagnostics."""
    from sqlalchemy import text
    counts = {}
    for table in ("users", "products", "sales_transactions", "documents"):
        counts[table] = db.session.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
    return api_ok({
        "status": "ok",
        "database": "connected",
        "tables": counts,
    })


@api_bp.get("")
def index():
    """Machine-readable list of available endpoints."""
    return api_ok({
        "endpoints": [
            {"path": "/api/me", "method": "GET", "roles": "authenticated"},
            {"path": "/api/kpis", "method": "GET", "roles": "Administrator, Management, Analyst, Department Employee (own department)"},
            {"path": "/api/sales/monthly", "method": "GET", "roles": "Administrator, Management, Analyst, Department Employee"},
            {"path": "/api/sales/by-category", "method": "GET", "roles": "Administrator, Management, Analyst, Department Employee"},
            {"path": "/api/sales/top-products", "method": "GET", "roles": "Administrator, Management, Analyst, Department Employee"},
            {"path": "/api/sales/by-customer", "method": "GET", "roles": "Administrator, Management, Analyst, Department Employee"},
            {"path": "/api/sales/by-status", "method": "GET", "roles": "Administrator, Management, Analyst"},
            {"path": "/api/inventory/summary", "method": "GET", "roles": "all roles"},
            {"path": "/api/inventory/alerts", "method": "GET", "roles": "all roles"},
            {"path": "/api/inventory/stock", "method": "GET", "roles": "all roles"},
            {"path": "/api/inventory/by-warehouse", "method": "GET", "roles": "all roles"},
            {"path": "/api/suppliers/performance", "method": "GET", "roles": "all roles"},
            {"path": "/api/suppliers/spend-by-category", "method": "GET", "roles": "all roles"},
            {"path": "/api/finance/summary", "method": "GET", "roles": "Administrator, Management, Analyst, Department Employee"},
            {"path": "/api/finance/monthly", "method": "GET", "roles": "Administrator, Management, Analyst, Department Employee"},
            {"path": "/api/finance/budget-vs-actual", "method": "GET", "roles": "Administrator, Management, Analyst"},
            {"path": "/api/admin/users", "method": "GET", "roles": "Administrator"},
            {"path": "/api/audit/recent", "method": "GET", "roles": "Administrator, Management (summary)"},
        ]
    })


# ---------------------------------------------------------------------------
# Current user
# ---------------------------------------------------------------------------
@api_bp.get("/me")
def me():
    """Profile and effective permissions of the signed-in user."""
    if not current_user.is_authenticated:
        return api_error(401, "UNAUTHENTICATED", "Sign in to access this resource.")
    return api_ok({
        "user": current_user.to_dict(),
        "permissions": {
            "view_company_wide": current_user.role in ("Administrator", "Management", "Analyst"),
            "department_scope": current_user.role == "Department Employee",
            "manage_users": current_user.role == "Administrator",
            "view_audit_log": current_user.role in ("Administrator", "Management"),
            "generate_reports": True,
        },
    })


# ---------------------------------------------------------------------------
# Module A — Executive Dashboard
# ---------------------------------------------------------------------------
@api_bp.get("/kpis")
@role_required(*OPERATIONAL_ROLES)
def get_kpis():
    """Headline KPIs, period comparisons and stock alerts."""
    return api_ok(kpis.executive_kpis(department_scope()))


# ---------------------------------------------------------------------------
# Module B — Sales Intelligence
# ---------------------------------------------------------------------------
@api_bp.get("/sales/monthly")
@analyst_required
def sales_monthly():
    return api_ok({"monthly": sales.monthly_revenue(department_scope())})


@api_bp.get("/sales/by-category")
@analyst_required
def sales_by_category():
    return api_ok({"categories": sales.by_category(department_scope())})


@api_bp.get("/sales/top-products")
@analyst_required
def sales_top_products():
    limit = _int_param("limit", 10, 1, 50)
    order = request.args.get("order", "desc").lower()
    if order not in ("asc", "desc"):
        raise ValueError("'order' must be 'asc' or 'desc'.")
    return api_ok({
        "order": order,
        "limit": limit,
        "products": sales.top_products(limit=limit, order=order, scope_dept=department_scope()),
    })


@api_bp.get("/sales/by-customer")
@analyst_required
def sales_by_customer():
    limit = _int_param("limit", 10, 1, 50)
    return api_ok({"customers": sales.by_customer(limit=limit, scope_dept=department_scope())})


@api_bp.get("/sales/by-status")
@analyst_required
def sales_by_status():
    return api_ok({"statuses": sales.by_status()})


# ---------------------------------------------------------------------------
# Module C — Inventory Intelligence
# ---------------------------------------------------------------------------
@api_bp.get("/inventory/summary")
@role_required(*OPERATIONAL_ROLES)
def inventory_summary():
    return api_ok(inventory.summary())


@api_bp.get("/inventory/alerts")
@role_required(*OPERATIONAL_ROLES)
def inventory_alerts():
    return api_ok({"alerts": inventory.alerts()})


@api_bp.get("/inventory/stock")
@role_required(*OPERATIONAL_ROLES)
def inventory_stock():
    warehouse = request.args.get("warehouse") or None
    status = request.args.get("status") or None
    if status and status not in ("In Stock", "Low Stock", "Out of Stock"):
        raise ValueError("'status' must be one of: In Stock, Low Stock, Out of Stock.")
    limit = _int_param("limit", 200, 1, 1000)
    return api_ok({
        "stock": inventory.stock_levels(warehouse=warehouse, status=status, limit=limit)
    })


@api_bp.get("/inventory/by-warehouse")
@role_required(*OPERATIONAL_ROLES)
def inventory_by_warehouse():
    return api_ok({"warehouses": inventory.by_warehouse()})


# ---------------------------------------------------------------------------
# Module D — Supplier Intelligence
# ---------------------------------------------------------------------------
@api_bp.get("/suppliers/performance")
@role_required(*OPERATIONAL_ROLES)
def suppliers_performance():
    return api_ok({"suppliers": suppliers.performance()})


@api_bp.get("/suppliers/spend-by-category")
@role_required(*OPERATIONAL_ROLES)
def suppliers_spend_by_category():
    return api_ok({"categories": suppliers.spend_by_category()})


# ---------------------------------------------------------------------------
# Module E — Financial Intelligence
# ---------------------------------------------------------------------------
@api_bp.get("/finance/summary")
@analyst_required
def finance_summary():
    return api_ok(finance.summary(department_scope()))


@api_bp.get("/finance/monthly")
@analyst_required
def finance_monthly():
    return api_ok({"monthly": finance.monthly(department_scope())})


@api_bp.get("/finance/budget-vs-actual")
@analyst_required
def finance_budget_vs_actual():
    department_id = request.args.get("department_id", type=int)
    year = request.args.get("year", type=int)
    return api_ok({
        "budget": finance.budget_vs_actual(department_id=department_id, year=year)
    })


# ---------------------------------------------------------------------------
# Module F/H — Administration & audit
# ---------------------------------------------------------------------------
@api_bp.get("/admin/users")
@admin_required
def admin_users():
    """User management list — Administrator only."""
    users = User.query.order_by(User.role, User.last_name).all()
    return api_ok({
        "users": [
            {
                "user_id": u.user_id,
                "employee_number": u.employee_number,
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role,
                "department": u.department.department_name if u.department else None,
                "is_active": bool(u.is_active),
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ]
    })


@api_bp.get("/audit/recent")
def audit_recent():
    """Audit trail: full detail for Administrators, an action summary for Management."""
    if not current_user.is_authenticated:
        return api_error(401, "UNAUTHENTICATED", "Sign in to access this resource.")
    if current_user.role not in ("Administrator", "Management"):
        return api_error(403, "FORBIDDEN", "This action requires one of: Administrator, Management.")

    limit = _int_param("limit", 50, 1, 500)

    if current_user.role == "Administrator":
        rows = (AuditLog.query.order_by(AuditLog.created_at.desc())
                .limit(limit).all())
        data = {
            "mode": "full",
            "entries": [
                {
                    "audit_id": r.audit_id,
                    "user": r.user.full_name if r.user else None,
                    "action": r.action,
                    "entity_type": r.entity_type,
                    "entity_id": r.entity_id,
                    "details": r.details,
                    "ip_address": r.ip_address,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ],
        }
    else:
        from sqlalchemy import text
        rows = db.session.execute(text(
            "SELECT action, COUNT(*) AS n, MAX(created_at) AS last "
            "FROM audit_log GROUP BY action ORDER BY n DESC"
        )).all()
        data = {
            "mode": "summary",
            "actions": [
                {"action": r[0], "count": int(r[1]),
                 "last_occurred": _iso(r[2])}
                for r in rows
            ],
        }

    return api_ok(data)
