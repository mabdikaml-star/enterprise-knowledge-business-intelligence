"""
tests/test_phase4_api.py
------------------------
Phase 4 exit criteria, expressed as executable tests:

  1. Login works for every role
  2. The API returns correct KPI JSON
  3. Unauthorised access is blocked

Run:  pytest -q
"""

import pytest

from tests.conftest import DEMO_ACCOUNTS, api_get, login


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------
def test_health_is_public_and_reports_tables(client):
    status, body = api_get(client, "/api/health")
    assert status == 200
    assert body["success"] is True
    assert body["data"]["status"] == "ok"
    assert body["data"]["tables"]["users"] == 12
    assert body["data"]["tables"]["products"] == 82


def test_api_index_lists_endpoints(client):
    status, body = api_get(client, "/api")
    assert status == 200
    paths = {e["path"] for e in body["data"]["endpoints"]}
    assert "/api/kpis" in paths
    assert "/api/admin/users" in paths


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("role", list(DEMO_ACCOUNTS))
def test_login_works_for_every_role(client, role):
    login(client, role)
    status, body = api_get(client, "/api/me")
    assert status == 200
    assert body["data"]["user"]["role"] == role


def test_login_rejects_wrong_password(client):
    response = client.post("/auth/login",
                           data={"email": "aisha.kamal@kamal.co.za", "password": "wrong"},
                           follow_redirects=True)
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data
    # Still anonymous
    status, _ = api_get(client, "/api/kpis")
    assert status == 401


def test_login_page_renders(client):
    response = client.get("/auth/login")
    assert response.status_code == 200
    assert b"Sign in" in response.data


def test_logout_clears_session(client):
    login(client, "Administrator")
    client.get("/auth/logout", follow_redirects=True)
    status, _ = api_get(client, "/api/me")
    assert status == 401


def test_login_is_written_to_audit_log(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/audit/recent?limit=200")
    assert status == 200
    actions = [e["action"] for e in body["data"]["entries"]]
    assert "LOGIN" in actions


# ---------------------------------------------------------------------------
# Unauthorised access is blocked
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("path", [
    "/api/kpis",
    "/api/sales/monthly",
    "/api/sales/by-category",
    "/api/sales/top-products",
    "/api/finance/summary",
    "/api/admin/users",
    "/api/audit/recent",
])
def test_anonymous_requests_are_rejected(client, path):
    status, body = api_get(client, path)
    assert status == 401
    assert body["success"] is False
    assert body["error"]["code"] == "UNAUTHENTICATED"


def test_employee_cannot_manage_users(client):
    login(client, "Department Employee")
    status, body = api_get(client, "/api/admin/users")
    assert status == 403
    assert body["error"]["code"] == "FORBIDDEN"


def test_analyst_cannot_manage_users(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/admin/users")
    assert status == 403


def test_management_cannot_manage_users(client):
    login(client, "Management")
    status, body = api_get(client, "/api/admin/users")
    assert status == 403


def test_employee_cannot_read_audit_log(client):
    login(client, "Department Employee")
    status, _ = api_get(client, "/api/audit/recent")
    assert status == 403


# ---------------------------------------------------------------------------
# Module A — Executive KPIs
# ---------------------------------------------------------------------------
def test_kpis_returns_company_wide_figures(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/kpis")
    assert status == 200

    data = body["data"]
    assert data["scope"] == "company"
    assert data["currency"] == "ZAR"

    totals = data["totals"]
    # Values verified against database/seed/seed_all.py output
    assert totals["revenue_ex_vat"] == pytest.approx(41_570_029.34, rel=1e-6)
    assert totals["orders"] == 10_256
    assert totals["units_sold"] == pytest.approx(745_711, rel=1e-6)
    assert totals["active_customers"] == 48
    assert totals["active_suppliers"] == 15

    # Profitability reconciles: revenue - COGS - opex = net profit
    assert totals["gross_profit"] == pytest.approx(
        totals["revenue_ex_vat"] - totals["cost_of_goods_sold"], abs=0.01)
    assert totals["net_profit"] == pytest.approx(
        totals["gross_profit"] - totals["operating_expenses"], abs=0.01)
    assert totals["net_margin_pct"] == pytest.approx(6.6, abs=0.1)


def test_kpis_period_is_the_latest_trading_month(client):
    login(client, "Management")
    status, body = api_get(client, "/api/kpis")
    period = body["data"]["period"]
    assert period["month"] == "2026-11"
    assert period["previous_month"] == "2026-10"
    assert period["year_ago_month"] == "2025-11"
    assert period["label"] == "November 2026"


def test_kpis_for_employee_are_department_scoped(client):
    login(client, "Department Employee")
    status, body = api_get(client, "/api/kpis")
    data = body["data"]

    assert data["scope"] == "department"
    assert data["totals"]["cogs_basis"] == "sales_cost"


def test_warehouse_employee_sees_no_sales_revenue(client):
    """
    Department filtering really restricts the data: a Warehouse employee has
    no sales at all, because every sale is attributed to the Sales department.
    """
    from tests.conftest import login_email
    login_email(client, "pieter.botha@kamal.co.za")
    status, body = api_get(client, "/api/kpis")
    data = body["data"]

    assert data["scope"] == "department"
    assert data["totals"]["revenue_ex_vat"] == 0
    assert data["totals"]["orders"] == 0
    assert data["totals"]["cogs_basis"] == "sales_cost"


def test_alerts_are_reported(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/kpis")
    alerts = body["data"]["alerts"]
    assert alerts["low_stock"] == 10
    assert alerts["out_of_stock"] == 6


# ---------------------------------------------------------------------------
# Module B — Sales
# ---------------------------------------------------------------------------
def test_monthly_sales_shape(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/sales/monthly")
    monthly = body["data"]["monthly"]
    assert status == 200
    assert len(monthly) == 23                      # Jan 2025 -> Nov 2026
    assert monthly[0]["month"] == "2025-01"
    assert monthly[-1]["month"] == "2026-11"
    # December is the seasonal peak
    december = next(m for m in monthly if m["month"] == "2025-12")
    assert december["revenue_ex_vat"] > max(
        m["revenue_ex_vat"] for m in monthly if m["month"].startswith("2025")
        and m["month"] != "2025-12")


def test_top_products_supports_both_directions(client):
    login(client, "Analyst")
    _, best = api_get(client, "/api/sales/top-products?limit=5&order=desc")
    _, worst = api_get(client, "/api/sales/top-products?limit=5&order=asc")

    best_rev = [p["revenue"] for p in best["data"]["products"]]
    worst_rev = [p["revenue"] for p in worst["data"]["products"]]
    assert best_rev == sorted(best_rev, reverse=True)
    assert worst_rev == sorted(worst_rev)
    assert best_rev[0] > worst_rev[0]


def test_invalid_query_parameter_returns_400(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/sales/top-products?limit=not-a-number")
    assert status == 400
    assert body["error"]["code"] == "BAD_REQUEST"


# ---------------------------------------------------------------------------
# Module C — Inventory
# ---------------------------------------------------------------------------
def test_inventory_summary_counts_reconcile(client):
    login(client, "Department Employee")
    status, body = api_get(client, "/api/inventory/summary")
    data = body["data"]
    assert status == 200
    assert data["in_stock"] + data["low_stock"] + data["out_of_stock"] == data["total_lines"]
    assert data["total_lines"] == 187


def test_inventory_alerts_lists_low_and_out_of_stock(client):
    login(client, "Management")
    status, body = api_get(client, "/api/inventory/alerts")
    alerts = body["data"]["alerts"]
    assert status == 200
    assert len(alerts) == 16                    # 10 low + 6 out
    assert all(a["quantity_on_hand"] <= a["reorder_level"] for a in alerts)


def test_inventory_stock_filter_by_status(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/inventory/stock?status=Out%20of%20Stock")
    stock = body["data"]["stock"]
    assert status == 200
    assert len(stock) == 6
    assert all(row["status"] == "Out of Stock" for row in stock)


# ---------------------------------------------------------------------------
# Module D — Suppliers
# ---------------------------------------------------------------------------
def test_supplier_performance_has_on_time_percentages(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/suppliers/performance")
    suppliers = body["data"]["suppliers"]
    assert status == 200
    assert len(suppliers) == 15
    for s in suppliers:
        if s["received"]:
            assert 0 <= s["on_time_pct"] <= 100
            assert s["on_time"] + s["late"] == s["received"]


# ---------------------------------------------------------------------------
# Module E — Finance
# ---------------------------------------------------------------------------
def test_finance_summary_balances(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/finance/summary")
    data = body["data"]
    assert status == 200
    assert data["net_result"] == pytest.approx(
        data["total_income"] - data["total_expenses"], abs=0.01)
    assert data["vat_basis"] == "ex_vat"


def test_finance_monthly_covers_every_month(client):
    login(client, "Management")
    status, body = api_get(client, "/api/finance/monthly")
    monthly = body["data"]["monthly"]
    assert status == 200
    months = [m["month"] for m in monthly]
    assert months[0] == "2025-01"
    assert "2026-11" in months
    # Every month reconciles: income - expenses = profit
    for row in monthly:
        assert row["profit"] == pytest.approx(row["income"] - row["expenses"], abs=0.01)


def test_budget_vs_actual_returns_variances(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/finance/budget-vs-actual?department_id=1")
    budget = body["data"]["budget"]
    assert status == 200
    assert budget
    assert all("variance" in row and "variance_pct" in row for row in budget)


# ---------------------------------------------------------------------------
# Module F/H — Administration & audit
# ---------------------------------------------------------------------------
def test_admin_can_list_users(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/admin/users")
    assert status == 200
    users = body["data"]["users"]
    assert len(users) == 12
    assert {u["role"] for u in users} == set(DEMO_ACCOUNTS)


def test_management_gets_audit_summary(client):
    login(client, "Management")
    status, body = api_get(client, "/api/audit/recent")
    assert status == 200
    assert body["data"]["mode"] == "summary"
    assert "actions" in body["data"]


def test_admin_gets_full_audit_entries(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/audit/recent")
    assert status == 200
    assert body["data"]["mode"] == "full"
    assert "entries" in body["data"]


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_dashboard_renders_for_authenticated_user(client):
    login(client, "Management")
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert b"Executive Dashboard" in response.data
