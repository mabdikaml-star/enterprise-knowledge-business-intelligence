"""
tests/test_phase5_pages.py
--------------------------
Phase 5 exit criteria as tests:

  1. Every module page renders for an authorised user
  2. Role-restricted pages are blocked for other roles
  3. Pages contain the chart canvases and static assets they need
"""

import pytest

from tests.conftest import api_get, login

# Pages that every authenticated role may open
ALL_ROLE_PAGES = [
    "/dashboard",
    "/sales",
    "/inventory",
    "/suppliers",
    "/financial",
    "/knowledge",
    "/dss",
    "/reports",
]

CHART_IDS = {
    "/dashboard": ["chart-performance", "chart-category", "chart-orders"],
    "/sales": ["chart-sales-trend", "chart-sales-category", "chart-sales-status"],
    "/inventory": ["chart-inv-warehouse", "chart-inv-status"],
    "/suppliers": ["chart-supplier-category"],
    "/financial": ["chart-fin-performance", "chart-fin-expenses"],
}


@pytest.mark.parametrize("role", ["Administrator", "Management", "Analyst", "Department Employee"])
@pytest.mark.parametrize("path", ALL_ROLE_PAGES)
def test_every_page_renders_for_every_role(client, role, path):
    login(client, role)
    response = client.get(path)
    assert response.status_code == 200, f"{role} could not open {path}"
    assert b"EKBI" in response.data


def test_dashboard_contains_chart_canvases(client):
    login(client, "Administrator")
    html = client.get("/dashboard").data.decode()
    for canvas_id in CHART_IDS["/dashboard"]:
        assert f'id="{canvas_id}"' in html, f"missing canvas {canvas_id}"


@pytest.mark.parametrize("path,canvas_ids", [(p, c) for p, c in CHART_IDS.items()])
def test_each_module_page_has_its_charts(client, path, canvas_ids):
    login(client, "Analyst")
    html = client.get(path).data.decode()
    for canvas_id in canvas_ids:
        assert f'id="{canvas_id}"' in html, f"{path} missing canvas {canvas_id}"


def test_sidebar_shows_all_eight_modules(client):
    login(client, "Management")
    html = client.get("/dashboard").data.decode()
    for label in ["Executive Dashboard", "Sales Intelligence", "Inventory Intelligence",
                  "Supplier Intelligence", "Financial Intelligence", "Knowledge Portal",
                  "Decision Support", "Reports Centre"]:
        assert label in html


def test_admin_pages_blocked_for_analyst(client):
    login(client, "Analyst")
    assert client.get("/users").status_code == 403
    assert client.get("/audit").status_code == 403


def test_admin_pages_blocked_for_management(client):
    login(client, "Management")
    assert client.get("/users").status_code == 403
    assert client.get("/audit").status_code == 200


def test_admin_pages_open_for_administrator(client):
    login(client, "Administrator")
    assert client.get("/users").status_code == 200
    assert client.get("/audit").status_code == 200


def test_login_page_lists_demo_accounts(client):
    html = client.get("/auth/login").data.decode()
    assert "aisha.kamal@kamal.co.za" in html
    assert 'name="csrf_token"' in html


def test_landing_page_is_public(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Eight interconnected modules" in response.data


def test_chart_library_is_served_locally(client):
    """The dashboard must not depend on a CDN — Chart.js is bundled."""
    response = client.get("/static/js/vendor/chart.umd.js")
    assert response.status_code == 200
    assert b"Chart.js" in response.data


def test_stylesheet_and_scripts_are_served(client):
    for asset in ["/static/css/app.css", "/static/js/app.js", "/static/js/charts.js"]:
        assert client.get(asset).status_code == 200


def test_api_data_feeds_every_chart(client):
    """Each chart has a working endpoint behind it."""
    login(client, "Analyst")
    for path in ["/api/kpis", "/api/finance/monthly", "/api/sales/by-category",
                 "/api/sales/monthly", "/api/inventory/summary",
                 "/api/suppliers/performance", "/api/suppliers/spend-by-category",
                 "/api/finance/summary", "/api/finance/budget-vs-actual"]:
        status, body = api_get(client, path)
        assert status == 200, f"{path} failed"
        assert body["success"] is True
