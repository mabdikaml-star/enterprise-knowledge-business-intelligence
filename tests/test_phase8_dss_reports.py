"""
tests/test_phase8_dss_reports.py
--------------------------------
Phase 8 exit criteria as tests:

  1. The DSS and Reports Centre pages render for every role
  2. Recommendations are structured, prioritised and evidence-backed
  3. Every rule is documented in the rulebook
  4. Reports export to CSV, Excel and PDF from the same definition
  5. Exports are role-scoped and written to the audit trail
"""

import io
import zipfile

import pytest

from tests.conftest import api_get, login, login_email


# ---------------------------------------------------------------------------
# 1. Pages
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("path,marker", [("/dss", 'id="rec-list"'), ("/reports", 'id="report-grid"')])
@pytest.mark.parametrize("role", ["Administrator", "Management", "Analyst", "Department Employee"])
def test_pages_render_for_every_role(client, role, path, marker):
    login(client, role)
    response = client.get(path)
    assert response.status_code == 200
    assert marker in response.data.decode()


@pytest.mark.parametrize("path", ["/dss", "/reports"])
def test_pages_require_sign_in(client, path):
    response = client.get(path, follow_redirects=False)
    assert response.status_code == 302


# ---------------------------------------------------------------------------
# 2. Recommendations
# ---------------------------------------------------------------------------
def test_recommendations_are_well_formed(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/dss/recommendations")
    assert status == 200
    data = body["data"]

    assert data["total"] == len(data["items"])
    assert sum(data["counts"].values()) == data["total"]
    assert data["period"], "the DSS should report the trading month it evaluated"

    for item in data["items"]:
        assert item["severity"] in ("critical", "warning", "info")
        assert item["title"]
        assert item["rule"]
        assert item["evidence"], "every recommendation must carry evidence"
        assert item["recommended_action"]
        assert item["module"]
        assert item["link"].startswith("/")
        assert item["impact"]


def test_recommendations_are_sorted_by_severity(client):
    login(client, "Administrator")
    _, body = api_get(client, "/api/dss/recommendations")
    order = {"critical": 0, "warning": 1, "info": 2}
    severities = [item["severity"] for item in body["data"]["items"]]
    assert severities == sorted(severities, key=lambda s: order[s])


def test_stockout_rule_finds_the_out_of_stock_lines(client):
    """The seed contains six out-of-stock lines, so the rule must fire."""
    login(client, "Administrator")
    _, body = api_get(client, "/api/dss/recommendations")
    stockouts = [i for i in body["data"]["items"] if i["rule"] == "stockout_risk"]
    assert len(stockouts) == 6
    assert all(i["severity"] == "critical" for i in stockouts)


def test_supplier_gap_rule_fires_for_underperforming_suppliers(client):
    login(client, "Administrator")
    _, body = api_get(client, "/api/dss/recommendations")
    gaps = [i for i in body["data"]["items"] if i["rule"] == "supplier_reliability_gap"]
    assert gaps, "expected at least one supplier with a reliability gap"
    for item in gaps:
        assert item["severity"] in ("warning", "critical")


def test_concentration_rule_reports_the_top_products_share(client):
    login(client, "Administrator")
    _, body = api_get(client, "/api/dss/recommendations")
    concentration = [i for i in body["data"]["items"] if i["rule"] == "revenue_concentration"]
    assert concentration
    assert "top 10 products" in concentration[0]["title"].lower()


def test_no_rule_error_entries_in_the_default_dataset(client):
    """Every rule must run cleanly against the seeded database."""
    login(client, "Administrator")
    _, body = api_get(client, "/api/dss/recommendations")
    errors = [i for i in body["data"]["items"] if i["rule"] == "rule_error"]
    assert not errors, f"rules failed: {[e['title'] for e in errors]}"


def test_dss_is_available_to_every_authenticated_role(client):
    for role in ["Administrator", "Management", "Analyst", "Department Employee"]:
        login(client, role)
        status, _ = api_get(client, "/api/dss/recommendations")
        assert status == 200, role


def test_dss_requires_sign_in(client):
    status, body = api_get(client, "/api/dss/recommendations")
    assert status == 401


# ---------------------------------------------------------------------------
# 3. Rulebook
# ---------------------------------------------------------------------------
def test_rulebook_lists_every_rule(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/dss/rules")
    assert status == 200
    rules = body["data"]["rules"]
    ids = {rule["id"] for rule in rules}
    assert {
        "stockout_risk", "low_stock", "overstock", "supplier_reliability_gap",
        "margin_pressure", "budget_overspend", "revenue_decline",
        "revenue_concentration", "retention_review", "data_quality",
    } <= ids
    for rule in rules:
        assert rule["name"] and rule["description"] and rule["module"]


def test_rulebook_exposes_thresholds(client):
    login(client, "Management")
    _, body = api_get(client, "/api/dss/rules")
    thresholds = body["data"]["thresholds"]
    assert thresholds["budget_overspend_pct"] == 10
    assert thresholds["retention_days"] == 90


# ---------------------------------------------------------------------------
# 4. Reports
# ---------------------------------------------------------------------------
def test_catalogue_lists_seven_reports(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/reports")
    assert status == 200
    reports = body["data"]["reports"]
    assert len(reports) == 7
    assert {r["code"] for r in reports} == {
        "sales-performance", "inventory-status", "supplier-scorecard",
        "financial-summary", "budget-variance", "knowledge-register", "data-quality",
    }
    for report in reports:
        assert report["formats"] == ["csv", "xlsx", "pdf"]
        assert report["rows"] > 0
        assert report["title"] and report["description"]


@pytest.mark.parametrize("fmt,marker", [
    ("csv", b"Month,Category"),
    ("xlsx", b"PK"),
    ("pdf", b"%PDF"),
])
def test_every_format_downloads(client, fmt, marker):
    login(client, "Administrator")
    response = client.get(f"/api/reports/sales-performance/download?format={fmt}")
    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.data[:8].startswith(marker) or marker in response.data[:2000]


def test_csv_has_a_header_row_and_data(client):
    login(client, "Administrator")
    response = client.get("/api/reports/sales-performance/download?format=csv")
    text = response.data.decode("utf-8-sig")
    lines = [line for line in text.splitlines() if line.strip()]
    assert lines[0].startswith("Month,Category,Orders,Units,Revenue")
    assert len(lines) > 100


def test_xlsx_is_a_valid_workbook(client):
    from openpyxl import load_workbook

    login(client, "Administrator")
    response = client.get("/api/reports/inventory-status/download?format=xlsx")
    workbook = load_workbook(io.BytesIO(response.data))
    sheet = workbook.active
    assert sheet["A4"].value == "SKU"
    assert sheet.max_row > 100


def test_pdf_is_paginated_and_titled(client):
    login(client, "Administrator")
    response = client.get("/api/reports/supplier-scorecard/download?format=pdf")
    payload = response.data
    assert payload.startswith(b"%PDF")
    assert b"Kamal Wholesale Ltd" in payload


def test_unknown_report_returns_404(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/reports/not-a-report/download?format=csv")
    assert status == 404
    assert body["error"]["code"] == "NOT_FOUND"


def test_unsupported_format_returns_400(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/reports/sales-performance/download?format=docx")
    assert status == 400
    assert "Unsupported format" in body["error"]["message"]


def test_download_writes_an_audit_entry(client):
    login(client, "Administrator")
    client.get("/api/reports/sales-performance/download?format=pdf")
    status, body = api_get(client, "/api/audit/recent?limit=200")
    actions = [entry["action"] for entry in body["data"]["entries"]]
    assert "report.download" in actions


def test_reports_require_sign_in(client):
    status, body = api_get(client, "/api/reports/sales-performance/download?format=csv")
    assert status == 401
    assert body["error"]["code"] == "UNAUTHENTICATED"


# ---------------------------------------------------------------------------
# 5. Role scoping
# ---------------------------------------------------------------------------
def test_department_employee_export_is_scoped(app):
    """A Warehouse employee's sales report must be a subset of the company report."""
    admin = app.test_client()
    login(admin, "Administrator")
    admin_rows = len(admin.get("/api/reports/sales-performance/download?format=csv")
                     .data.decode("utf-8-sig").splitlines())

    staff = app.test_client()
    login_email(staff, "pieter.botha@kamal.co.za")     # Warehouse & Distribution
    scoped_rows = len(staff.get("/api/reports/sales-performance/download?format=csv")
                      .data.decode("utf-8-sig").splitlines())
    assert scoped_rows < admin_rows


def test_department_employee_budget_report_only_contains_their_department(client):
    login_email(client, "pieter.botha@kamal.co.za")
    text = client.get("/api/reports/budget-variance/download?format=csv").data.decode("utf-8-sig")
    departments = {line.split(",")[0] for line in text.splitlines()[1:] if line.strip()}
    assert departments == {"Warehouse & Distribution"}


def test_inventory_report_is_company_wide_for_every_role(client):
    login_email(client, "pieter.botha@kamal.co.za")
    response = client.get("/api/reports/inventory-status/download?format=csv")
    lines = [line for line in response.data.decode("utf-8-sig").splitlines() if line.strip()]
    assert len(lines) > 100


def test_catalogue_reports_the_scope(app):
    staff = app.test_client()
    login_email(staff, "pieter.botha@kamal.co.za")
    _, body = api_get(staff, "/api/reports")
    assert body["data"]["scope"] == "department"
    assert body["data"]["department"] == "Warehouse & Distribution"

    admin = app.test_client()
    login(admin, "Administrator")
    _, body = api_get(admin, "/api/reports")
    assert body["data"]["scope"] == "company"
