"""
tests/test_phase9_security.py
------------------------------
Phase 9 — security and compliance review as tests.

Covers:
  1. Transport-independent browser hardening (security headers)
  2. Authentication and session cookie flags
  3. Role-based access control on every restricted endpoint
  4. CSRF protection on state-changing requests
  5. Injection resistance (SQL injection through search parameters)
  6. Upload hardening (path traversal, oversized payloads)
  7. Data-at-rest hygiene (passwords are hashed, never stored in clear)
"""

import io
import os

import pytest

from backend.app import create_app
from backend.app.config import DevelopmentConfig
from tests.conftest import api_get, login, login_email


# ---------------------------------------------------------------------------
# 1. Security headers
# ---------------------------------------------------------------------------
def test_security_headers_are_present(client):
    response = client.get("/auth/login")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert "object-src 'none'" in response.headers["Content-Security-Policy"]


def test_clickjacking_protection_is_on_outside_development(client):
    response = client.get("/auth/login")
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_api_responses_are_never_cached(client):
    response = client.get("/api/health")
    assert response.headers["Cache-Control"] == "no-store"


class _PreviewConfig(DevelopmentConfig):
    SECRET_KEY = "test-preview-key"


def test_development_mode_allows_preview_framing():
    """The live demo must be embeddable; production denies framing."""
    app = create_app(_PreviewConfig)
    client = app.test_client()
    response = client.get("/auth/login")
    assert "X-Frame-Options" not in response.headers
    assert "frame-ancestors" not in response.headers["Content-Security-Policy"]


# ---------------------------------------------------------------------------
# 2. Authentication & sessions
# ---------------------------------------------------------------------------
def test_session_cookie_is_httponly_and_samesite(client):
    response = client.post("/auth/login", data={
        "email": "aisha.kamal@kamal.co.za", "password": "KamalAdmin@2026",
    })
    cookie_headers = response.headers.getlist("Set-Cookie")
    assert cookie_headers, "expected a session cookie"
    cookie = cookie_headers[0].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_passwords_are_hashed_not_stored_in_clear(app):
    with app.app_context():
        from backend.models import User

        user = User.query.filter_by(email="aisha.kamal@kamal.co.za").first()
        assert user is not None
        assert user.password_hash != "KamalAdmin@2026"
        assert "KamalAdmin@2026" not in (user.password_hash or "")
        assert len(user.password_hash or "") >= 32


def test_every_api_endpoint_requires_authentication(client):
    protected = [
        "/api/me", "/api/kpis",
        "/api/sales/monthly", "/api/sales/by-category", "/api/sales/top-products",
        "/api/sales/by-customer", "/api/sales/by-status",
        "/api/inventory/summary", "/api/inventory/alerts", "/api/inventory/stock",
        "/api/inventory/by-warehouse",
        "/api/suppliers/performance", "/api/suppliers/spend-by-category",
        "/api/finance/summary", "/api/finance/monthly", "/api/finance/budget-vs-actual",
        "/api/admin/users", "/api/audit/recent",
        "/api/knowledge/stats", "/api/knowledge/documents", "/api/knowledge/access-log",
        "/api/dss/recommendations", "/api/dss/rules",
        "/api/reports",
    ]
    for path in protected:
        status, body = api_get(client, path)
        assert status == 401, f"{path} answered without a session ({status})"
        assert body["error"]["code"] == "UNAUTHENTICATED"


def test_unknown_api_route_returns_json_404(client):
    status, body = api_get(client, "/api/does-not-exist")
    assert status == 404
    assert body["error"]["code"] == "NOT_FOUND"


# ---------------------------------------------------------------------------
# 3. Role-based access control
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("role", ["Management", "Analyst", "Department Employee"])
def test_user_management_is_administrator_only(client, role):
    login(client, role)
    status, body = api_get(client, "/api/admin/users")
    assert status == 403
    assert body["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize("role", ["Analyst", "Department Employee"])
def test_audit_log_is_closed_to_non_managers(client, role):
    login(client, role)
    status, _ = api_get(client, "/api/audit/recent")
    assert status == 403


def test_analyst_cannot_upload_documents(client):
    login(client, "Analyst")
    response = client.post(
        "/api/knowledge/documents",
        data={
            "title": "Should not exist",
            "department_id": "7",
            "category_id": "1",
            "file": (io.BytesIO(b"x"), "x.txt"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 403


def test_department_employee_cannot_reach_admin_pages(client):
    login(client, "Department Employee")
    for path in ["/users", "/audit"]:
        response = client.get(path)
        assert response.status_code == 403, path


# ---------------------------------------------------------------------------
# 4. CSRF
# ---------------------------------------------------------------------------
def test_state_changing_requests_require_a_csrf_token():
    """With CSRF protection enabled, a token-less login never signs the user in."""
    app = create_app(_PreviewConfig)
    client = app.test_client()
    response = client.post("/auth/login", data={
        "email": "aisha.kamal@kamal.co.za", "password": "KamalAdmin@2026",
    }, follow_redirects=False)
    # The attempt is bounced back to the sign-in page with an explanation.
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]
    # ...and no session was created.
    status, body = api_get(client, "/api/me")
    assert status == 401


def test_login_page_includes_a_csrf_token():
    app = create_app(_PreviewConfig)
    html = app.test_client().get("/auth/login").data.decode()
    assert "csrf_token" in html


# ---------------------------------------------------------------------------
# 5. Injection resistance
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("payload", [
    "' OR 1=1 --",
    "'; DROP TABLE documents; --",
    "%' UNION SELECT NULL, NULL --",
    "../../etc/passwd",
])
def test_search_rejects_sql_injection_patterns(client, payload):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents?q=" + payload)
    assert status == 200
    assert body["data"]["total"] == 0, f"injection payload matched documents: {payload}"


def test_invalid_sort_parameter_falls_back_safely(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents?sort=;DROP TABLE documents")
    assert status == 200
    assert body["data"]["total"] > 0


def test_reports_reject_unknown_codes(client):
    login(client, "Administrator")
    status, _ = api_get(client, "/api/reports/'; DROP TABLE users; --/download")
    assert status == 404


# ---------------------------------------------------------------------------
# 6. Upload hardening
# ---------------------------------------------------------------------------
def test_uploaded_filename_cannot_escape_the_upload_folder(client):
    login(client, "Administrator")
    response = client.post(
        "/api/knowledge/documents",
        data={
            "title": "Traversal test",
            "department_id": "7",
            "category_id": "1",
            "file": (io.BytesIO(b"traversal"), "../../../etc/passwd.txt"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 201
    stored = response.get_json()["data"]["document"]["file_path"]
    assert ".." not in stored
    assert stored.startswith("uploads/documents/")
    assert "/" not in stored.replace("uploads/documents/", "")


def test_oversized_upload_is_refused(client):
    login(client, "Administrator")
    big = io.BytesIO(b"x" * (7 * 1024 * 1024))
    response = client.post(
        "/api/knowledge/documents",
        data={
            "title": "Too large",
            "department_id": "7",
            "category_id": "1",
            "file": (big, "big.txt"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 413
    assert response.get_json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_upload_requires_a_file(client):
    login(client, "Administrator")
    response = client.post(
        "/api/knowledge/documents",
        data={"title": "No file", "department_id": "7", "category_id": "1"},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# 7. Data hygiene
# ---------------------------------------------------------------------------
def test_health_endpoint_does_not_leak_secrets(client):
    status, body = api_get(client, "/api/health")
    assert status == 200
    text = str(body)
    assert "SECRET_KEY" not in text
    assert "password" not in text.lower()


def test_error_responses_do_not_expose_tracebacks(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents/999999")
    assert status == 404
    assert "Traceback" not in str(body)
    assert "sqlalchemy" not in str(body).lower()


def test_uploaded_script_tags_are_stored_as_data(client):
    """XSS payloads must survive as data and be escaped by the client, never executed."""
    login(client, "Administrator")
    payload = "<script>alert('xss')</script>"
    response = client.post(
        "/api/knowledge/documents",
        data={
            "title": payload,
            "department_id": "7",
            "category_id": "1",
            "file": (io.BytesIO(b"body"), "x.txt"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 201
    document_id = response.get_json()["data"]["document"]["document_id"]

    detail = client.get(f"/api/knowledge/documents/{document_id}")
    assert detail.status_code == 200
    assert detail.mimetype == "application/json"
    # The page itself never renders document titles server-side.
    page = client.get("/knowledge").data.decode()
    assert payload not in page
