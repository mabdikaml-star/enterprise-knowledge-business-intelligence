"""
backend/routes/knowledge.py
---------------------------
Knowledge Management Portal API (Module F).

Endpoints
---------
GET  /api/knowledge/stats                     library headline numbers, categories, tags
GET  /api/knowledge/documents                 search / list / paginate
GET  /api/knowledge/documents/<id>            metadata, versions, permission flags
GET  /api/knowledge/documents/<id>/content    plain-text preview (searchable types only)
GET  /api/knowledge/documents/<id>/download   the file itself
POST /api/knowledge/documents                 upload (new document or new version)
PATCH /api/knowledge/documents/<id>           update metadata
GET  /api/knowledge/access-log                access trail (scoped by role)

Every endpoint is authenticated and every document read is re-authorised, so a
guessed document id never bypasses the access-level policy.
"""

from __future__ import annotations

import os

from flask import Blueprint, jsonify, request, send_file
from flask_login import current_user, login_required

from backend.models import Document
from backend.services import knowledge

from backend.utils.responses import api_error, api_ok

knowledge_bp = Blueprint("knowledge_api", __name__, url_prefix="/api/knowledge")


def _int_arg_form(name: str, default=None, low=1, high=10000):
    """Read an integer from form data (multipart uploads)."""
    raw = request.form.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"'{name}' must be an integer.")
    return max(low, min(high, value))


def _int_arg(name: str, default=None, low=1, high=10000):
    raw = request.args.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"'{name}' must be an integer.")
    return max(low, min(high, value))


@knowledge_bp.errorhandler(ValueError)
def _bad_request(error):
    return api_error(400, "BAD_REQUEST", str(error))


@knowledge_bp.errorhandler(knowledge.KnowledgeAccessError)
def _forbidden(error):
    return api_error(403, "FORBIDDEN", str(error))


@knowledge_bp.errorhandler(LookupError)
def _not_found(error):
    return api_error(404, "NOT_FOUND", "Document not found.")


# ---------------------------------------------------------------------------
# Library overview
# ---------------------------------------------------------------------------
@knowledge_bp.get("/stats")
@login_required
def stats():
    """Headline counts plus the filter vocabularies (categories, tags, departments)."""
    return api_ok({
        "stats": knowledge.library_stats(),
        "categories": knowledge.categories(),
        "tags": knowledge.tags(),
        "can_upload": knowledge.can_upload(),
        "upload_rules": {
            "allowed_extensions": sorted(knowledge.ALLOWED_EXTENSIONS),
            "max_upload_bytes": knowledge.MAX_UPLOAD_BYTES,
        },
    })


@knowledge_bp.get("/documents")
@login_required
def list_documents():
    """Search the library. Query parameters: q, category_id, department_id,
    access_level, lifecycle_status, tag, sort, page, per_page."""
    result = knowledge.search_documents(
        q=request.args.get("q") or None,
        category_id=_int_arg("category_id"),
        department_id=_int_arg("department_id"),
        access_level=request.args.get("access_level") or None,
        lifecycle_status=request.args.get("lifecycle_status") or None,
        tag=request.args.get("tag") or None,
        sort=request.args.get("sort") or "recent",
        page=_int_arg("page", default=1, low=1, high=1000),
        per_page=_int_arg("per_page", default=12, low=1, high=50),
    )
    return api_ok(result)


# ---------------------------------------------------------------------------
# Single document
# ---------------------------------------------------------------------------
@knowledge_bp.get("/documents/<int:document_id>")
@login_required
def document_detail(document_id: int):
    """Metadata, versions and permission flags. Records a 'View' access event."""
    document = db_get(document_id)
    try:
        knowledge.assert_can_view(document)
    except knowledge.KnowledgeAccessError as exc:
        # Deliberately indistinguishable from "not found": no existence oracle.
        return api_error(404, "NOT_FOUND", "Document not found.")
    knowledge.log_access(document_id, "View", request.remote_addr)
    return api_ok({"document": knowledge.get_document(document_id)})


@knowledge_bp.get("/documents/<int:document_id>/content")
@login_required
def document_content(document_id: int):
    """Return the text of a searchable attachment so the UI can preview it."""
    document = db_get(document_id)
    knowledge.assert_can_view(document)
    path = knowledge._absolute_path(document)
    if not os.path.isfile(path):
        return api_error(404, "NOT_FOUND", "The attached file is missing.")
    if knowledge._safe_extension(document.file_path) not in knowledge.SEARCHABLE_EXTENSIONS:
        return api_ok({
            "document_id": document_id,
            "previewable": False,
            "content": None,
            "message": "Preview is only available for plain-text, Markdown and CSV files.",
        })
    text = knowledge._read_text(path)
    return api_ok({
        "document_id": document_id,
        "previewable": True,
        "content": text,
        "truncated": len(text) >= 200_000,
    })


@knowledge_bp.get("/documents/<int:document_id>/download")
@login_required
def document_download(document_id: int):
    """Stream the file. Records a 'Download' access event."""
    document = db_get(document_id)
    knowledge.assert_can_view(document)
    path = knowledge._absolute_path(document)
    if not os.path.isfile(path):
        return api_error(404, "NOT_FOUND", "The attached file is missing.")
    knowledge.log_access(document_id, "Download", request.remote_addr)
    return send_file(
        path,
        as_attachment=True,
        download_name=document.file_name,
        max_age=0,
    )


def db_get(document_id: int):
    """Fetch a document or raise LookupError (mapped to 404)."""
    document = Document.query.get(document_id)
    if document is None:
        raise LookupError("Document not found.")
    return document


# ---------------------------------------------------------------------------
# Upload & metadata
# ---------------------------------------------------------------------------
@knowledge_bp.post("/documents")
@login_required
def upload_document():
    """
    Multipart upload. Fields: file, title, description, department_id,
    category_id, access_level, lifecycle_status, tags (comma-separated),
    change_notes, and optional document_id to add a new version.
    """
    if not knowledge.can_upload():
        return api_error(403, "FORBIDDEN", "Your role does not allow uploading documents.")
    if "file" not in request.files:
        return api_error(400, "BAD_REQUEST", "No file was submitted.")

    tags_raw = request.form.get("tags", "")
    tags = [t.strip() for t in tags_raw.replace(";", ",").split(",") if t.strip()]

    existing_id = request.form.get("document_id")
    try:
        existing_id = int(existing_id) if existing_id else None
    except ValueError:
        return api_error(400, "BAD_REQUEST", "'document_id' must be an integer.")

    try:
        document = knowledge.save_upload(
            file=request.files["file"],
            title=request.form.get("title", ""),
            description=request.form.get("description") or None,
            department_id=_int_arg_form("department_id"),
            category_id=_int_arg_form("category_id"),
            access_level=request.form.get("access_level", "Department"),
            lifecycle_status=request.form.get("lifecycle_status", "Draft"),
            tags=tags,
            change_notes=request.form.get("change_notes") or None,
            existing_document_id=existing_id,
        )
    except knowledge.KnowledgeAccessError as exc:
        return api_error(403, "FORBIDDEN", str(exc))
    except ValueError as exc:
        return api_error(400, "BAD_REQUEST", str(exc))

    return api_ok({"document": document}, status=201)


@knowledge_bp.patch("/documents/<int:document_id>")
@login_required
def patch_document(document_id: int):
    """Update document metadata (owner, Administrator or Management)."""
    payload = request.get_json(silent=True) or {}
    try:
        document = knowledge.update_metadata(document_id, **payload)
    except knowledge.KnowledgeAccessError as exc:
        return api_error(403, "FORBIDDEN", str(exc))
    except ValueError as exc:
        return api_error(400, "BAD_REQUEST", str(exc))
    return api_ok({"document": document})


# ---------------------------------------------------------------------------
# Governance
# ---------------------------------------------------------------------------
@knowledge_bp.get("/access-log")
@login_required
def access_log():
    """
    Access trail. Administrator and Management see the whole library's trail;
    every other role sees only their own access events.
    """
    if current_user.role in ("Administrator", "Management"):
        rows = knowledge.access_history(
            document_id=_int_arg("document_id"),
            limit=_int_arg("limit", default=50, low=1, high=200),
        )
    else:
        rows = [
            r for r in knowledge.access_history(limit=500)
            if r.get("user_id") == current_user.user_id
        ][:50]
    return api_ok({"events": rows, "visible_scope": (
        "all" if current_user.role in ("Administrator", "Management") else "own")})
