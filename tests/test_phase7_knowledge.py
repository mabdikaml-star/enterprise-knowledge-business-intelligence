"""
tests/test_phase7_knowledge.py
------------------------------
Phase 7 exit criteria as tests:

  1. The Knowledge Portal page renders for every role
  2. Search and listing respect document access levels
  3. Upload creates a document (or a new version) with tags, and is logged
  4. Uploads are refused for unauthorised roles, departments and file types
  5. Downloads are authorised per document
  6. Full-text search finds documents by their attachment contents
"""

import io

import pytest

from tests.conftest import api_get, login, login_email

# Documents fixed by the seed (see documentation/06_Sample_Data.md)
PUBLIC_DOC = 1          # POPIA Data Protection Policy — Public
RESTRICTED_DOC = 4      # Information Security Policy — Restricted, IT dept
SALES_DEPT_DOC = 5      # Sales Order Processing Procedure — Department, Sales
FINANCE_DEPT_DOC = 20   # Year-End Financial Report 2025 — Restricted, Finance
WAREHOUSE_DEPT_ID = 3


def _upload(client, **overrides):
    """Post a small text document; fields can be overridden per test."""
    payload = {
        "title": "Test Document",
        "description": "Uploaded by the automated test suite.",
        "department_id": "7",
        "category_id": "1",
        "access_level": "Department",
        "lifecycle_status": "Draft",
        "tags": "Testing, Automation",
    }
    payload.update(overrides)
    return client.post(
        "/api/knowledge/documents",
        data={
            **payload,
            "file": (io.BytesIO(b"Test document body containing the word zebra."), "test.txt"),
        },
        content_type="multipart/form-data",
    )


# ---------------------------------------------------------------------------
# 1. Page
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("role", ["Administrator", "Management", "Analyst", "Department Employee"])
def test_portal_page_renders_for_every_role(client, role):
    login(client, role)
    response = client.get("/knowledge")
    assert response.status_code == 200
    html = response.data.decode()
    assert "Knowledge Management Portal" in html
    assert 'id="doc-search"' in html
    assert 'id="doc-list"' in html


def test_portal_page_requires_sign_in(client):
    response = client.get("/knowledge", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_upload_button_is_hidden_for_analyst(client):
    """Analysts have read-only document access per the permission matrix."""
    login(client, "Analyst")
    html = client.get("/knowledge").data.decode()
    assert 'id="upload-open"' not in html


def test_upload_button_is_shown_for_department_employee(client):
    login(client, "Department Employee")
    html = client.get("/knowledge").data.decode()
    assert 'id="upload-open"' in html


# ---------------------------------------------------------------------------
# 2. Access levels
# ---------------------------------------------------------------------------
def test_administrator_sees_every_document(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents?per_page=50")
    assert status == 200
    assert body["data"]["total"] == 42


def test_analyst_cannot_open_a_restricted_document(client):
    login(client, "Analyst")
    status, body = api_get(client, f"/api/knowledge/documents/{RESTRICTED_DOC}")
    assert status == 404
    assert body["success"] is False


def test_management_cannot_open_a_restricted_document(client):
    """Restricted means restricted — Management is deliberately excluded."""
    login(client, "Management")
    status, _ = api_get(client, f"/api/knowledge/documents/{RESTRICTED_DOC}")
    assert status == 404


def test_public_document_is_readable_by_every_role(client):
    for role in ["Administrator", "Management", "Analyst", "Department Employee"]:
        login(client, role)
        status, body = api_get(client, f"/api/knowledge/documents/{PUBLIC_DOC}")
        assert status == 200, role
        assert body["data"]["document"]["access_level"] == "Public"


def test_department_employee_sees_only_their_department_documents(client):
    login_email(client, "pieter.botha@kamal.co.za")     # Warehouse & Distribution
    status, body = api_get(client, "/api/knowledge/documents?per_page=50")
    assert status == 200
    for item in body["data"]["items"]:
        assert item["access_level"] == "Public" or item["department_id"] == WAREHOUSE_DEPT_ID, (
            f"leaked {item['title']} ({item['department_name']}) to a Warehouse employee"
        )


def test_department_employee_cannot_open_another_departments_document(client):
    login_email(client, "pieter.botha@kamal.co.za")
    status, _ = api_get(client, f"/api/knowledge/documents/{SALES_DEPT_DOC}")
    assert status == 404


def test_restricted_list_is_filtered_for_analyst(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/knowledge/documents?access_level=Restricted")
    assert status == 200
    assert body["data"]["total"] == 0


# ---------------------------------------------------------------------------
# 3. Upload
# ---------------------------------------------------------------------------
def test_administrator_can_upload_a_document(client):
    login(client, "Administrator")
    response = _upload(client, title="Credit Control Policy")
    assert response.status_code == 201
    document = response.get_json()["data"]["document"]
    assert document["title"] == "Credit Control Policy"
    assert document["version_number"] == 1
    assert document["document_number"].startswith("DOC-")
    assert sorted(t["tag_name"] for t in document["tags"]) == ["Automation", "Testing"]


def test_uploading_again_creates_a_second_version(client):
    login(client, "Administrator")
    response = _upload(client, title="Version Test")
    document_id = response.get_json()["data"]["document"]["document_id"]

    second = _upload(client, title="Version Test", document_id=str(document_id),
                     change_notes="Second revision")
    assert second.status_code == 201
    updated = second.get_json()["data"]["document"]
    assert updated["version_number"] == 2
    assert [v["version_number"] for v in updated["versions"]] == [2, 1]
    assert updated["versions"][0]["change_notes"] == "Second revision"


def test_upload_writes_an_audit_entry(client):
    login(client, "Administrator")
    _upload(client, title="Audit Trail Test")
    status, body = api_get(client, "/api/audit/recent?limit=200")
    assert status == 200
    actions = [entry.get("action") for entry in body["data"]["entries"]]
    assert "document.upload" in actions


def test_analyst_cannot_upload(client):
    login(client, "Analyst")
    response = _upload(client)
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "FORBIDDEN"


def test_department_employee_cannot_upload_into_another_department(client):
    login_email(client, "pieter.botha@kamal.co.za")     # Warehouse, department 3
    response = _upload(client, department_id="7")       # IT department
    assert response.status_code == 403


def test_department_employee_can_upload_into_their_own_department(client):
    login_email(client, "pieter.botha@kamal.co.za")
    response = _upload(client, department_id=str(WAREHOUSE_DEPT_ID))
    assert response.status_code == 201
    assert response.get_json()["data"]["document"]["department_id"] == WAREHOUSE_DEPT_ID


def test_unsupported_file_type_is_rejected(client):
    login(client, "Administrator")
    response = client.post(
        "/api/knowledge/documents",
        data={
            "title": "Bad file",
            "department_id": "7",
            "category_id": "1",
            "file": (io.BytesIO(b"MZ\x90\x00"), "payload.exe"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert "Unsupported file type" in response.get_json()["error"]["message"]


def test_empty_title_is_rejected(client):
    login(client, "Administrator")
    response = _upload(client, title="   ")
    assert response.status_code == 400


def test_upload_creates_a_new_document_number_sequence(client):
    login(client, "Administrator")
    first = _upload(client, title="Numbering A").get_json()["data"]["document"]
    second = _upload(client, title="Numbering B").get_json()["data"]["document"]
    assert first["document_number"] != second["document_number"]


# ---------------------------------------------------------------------------
# 4. Search
# ---------------------------------------------------------------------------
def test_metadata_search_matches_title_and_tag(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents?q=POPIA")
    assert status == 200
    assert body["data"]["total"] >= 1
    assert any("POPIA" in item["title"] for item in body["data"]["items"])


def test_content_search_finds_a_document_by_its_body_text(client):
    """The word 'zebra' only exists inside the uploaded attachment."""
    login(client, "Administrator")
    _upload(client, title="Content Search Target")
    status, body = api_get(client, "/api/knowledge/documents?q=zebra")
    assert status == 200
    assert body["data"]["total"] == 1
    assert body["data"]["items"][0]["title"] == "Content Search Target"


def test_filters_combine(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents?access_level=Public&sort=title")
    assert status == 200
    assert all(item["access_level"] == "Public" for item in body["data"]["items"])
    titles = [item["title"] for item in body["data"]["items"]]
    assert titles == sorted(titles, key=str.lower)


def test_pagination_reports_pages(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents?per_page=10")
    assert status == 200
    assert body["data"]["per_page"] == 10
    assert body["data"]["pages"] >= 4
    assert len(body["data"]["items"]) == 10


def test_stats_report_library_totals(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/stats")
    assert status == 200
    stats = body["data"]["stats"]
    assert stats["total"] == 42
    assert stats["public"] + stats["department"] + stats["restricted"] == 42
    assert body["data"]["can_upload"] is True


def test_stats_are_scoped_for_a_department_employee(client):
    login_email(client, "pieter.botha@kamal.co.za")
    status, body = api_get(client, "/api/knowledge/stats")
    stats = body["data"]["stats"]
    assert stats["total"] < 42
    assert stats["restricted"] == 0


# ---------------------------------------------------------------------------
# 5. Download & preview
# ---------------------------------------------------------------------------
def test_download_returns_the_file_for_an_authorised_user(client):
    login(client, "Administrator")
    response = client.get(f"/api/knowledge/documents/{PUBLIC_DOC}/download")
    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]
    assert len(response.data) > 0


def test_download_is_refused_for_an_unauthorised_user(client):
    login(client, "Analyst")
    response = client.get(f"/api/knowledge/documents/{RESTRICTED_DOC}/download")
    assert response.status_code in (403, 404)


def test_content_preview_returns_text(client):
    login(client, "Administrator")
    status, body = api_get(client, f"/api/knowledge/documents/{PUBLIC_DOC}/content")
    assert status == 200
    assert body["data"]["previewable"] is True
    assert len(body["data"]["content"]) > 50


def test_unknown_document_returns_404(client):
    login(client, "Administrator")
    status, body = api_get(client, "/api/knowledge/documents/99999")
    assert status == 404
    assert body["error"]["code"] == "NOT_FOUND"


# ---------------------------------------------------------------------------
# 6. Access trail
# ---------------------------------------------------------------------------
def test_viewing_a_document_records_an_access_event(client):
    login(client, "Administrator")
    client.get(f"/api/knowledge/documents/{PUBLIC_DOC}")
    status, body = api_get(client, f"/api/knowledge/access-log?document_id={PUBLIC_DOC}")
    assert status == 200
    assert body["data"]["events"], "expected at least one access event"
    assert body["data"]["events"][0]["access_type"] == "View"


def test_access_log_is_scoped_for_non_managers(client):
    login(client, "Analyst")
    status, body = api_get(client, "/api/knowledge/access-log")
    assert status == 200
    assert body["data"]["visible_scope"] == "own"


def test_management_sees_the_full_access_trail(client):
    login(client, "Management")
    status, body = api_get(client, "/api/knowledge/access-log?limit=5")
    assert status == 200
    assert body["data"]["visible_scope"] == "all"
    assert len(body["data"]["events"]) <= 5
