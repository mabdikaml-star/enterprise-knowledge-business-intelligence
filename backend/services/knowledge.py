"""
backend/services/knowledge.py
-----------------------------
Knowledge Management Portal (Module F).

The portal is the operational face of the IKM framework: documents are stored
once, described with metadata, classified by access level, versioned, and every
access is logged. This module implements:

* **visibility rules** — Public / Department / Restricted, layered on top of the
  Phase 1 role matrix;
* **retrieval** — metadata search (title, description, number, tags) plus
  content search across plain-text attachments;
* **versioning** — uploading a file for an existing document creates a new
  version instead of overwriting the old one;
* **governance** — access logging and retention dates.

Nothing here trusts the client: every read and download re-checks permission.
"""

from __future__ import annotations

import os
import re
import uuid
from datetime import date, datetime
from typing import Iterable

from flask import current_app
from flask_login import current_user
from sqlalchemy import text

from backend.app.extensions import db
from backend.models import (
    AuditLog,
    Document,
    DocumentAccessLog,
    DocumentCategory,
    DocumentTag,
    DocumentTagMap,
    DocumentVersion,
)

# ---------------------------------------------------------------------------
# Policy
# ---------------------------------------------------------------------------
# Roles allowed to upload new documents / new versions.
UPLOAD_ROLES = ("Administrator", "Management", "Department Employee")
# File extensions accepted for upload.
ALLOWED_EXTENSIONS = {"txt", "md", "csv", "pdf", "png", "jpg", "jpeg", "docx", "xlsx"}
# Maximum upload size in bytes (5 MB) — a deliberate governance limit.
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
# Extensions whose text content is indexed for full-text search.
SEARCHABLE_EXTENSIONS = {"txt", "md", "csv"}


class KnowledgeAccessError(PermissionError):
    """Raised when a user attempts to access a document they may not see."""


def _run(sql: str, params: dict | None = None):
    """Execute raw SQL through SQLAlchemy 2.x, which requires text()."""
    return db.session.execute(text(sql), params or {})


def _safe_extension(file_name: str) -> str:
    return os.path.splitext(file_name or "")[1].lower().lstrip(".")


def _is_allowed(file_name: str) -> bool:
    return _safe_extension(file_name) in ALLOWED_EXTENSIONS


def can_upload(user=None) -> bool:
    user = user or current_user
    return bool(user and user.is_authenticated and user.role in UPLOAD_ROLES)


def _can_view(access_level, department_id, owner_user_id, user=None) -> bool:
    """
    Access-level policy.

    Public      → any authenticated user.
    Department  → members of the document's department, plus Administrator and
                  Management (company-wide read).
    Restricted  → Administrator, or the document's owner only. Management is
                  deliberately excluded: a document marked Restricted is not
                  company-wide reading material.

    The role matrix in `documentation/01_Requirements_Analysis.md` is the
    authority; this function is its enforcement point.
    """
    user = user or current_user
    if not user or not user.is_authenticated:
        return False
    if user.role == "Administrator":
        return True

    level = (access_level or "Department").strip().lower()
    if level == "public":
        return True
    if level == "restricted":
        # Restricted means restricted: only the owner (Administrators already
        # passed above). Management does NOT get company-wide read here.
        return owner_user_id == user.user_id
    if user.role == "Management":
        return True          # company-wide read for Department-classified documents
    # Department
    return department_id == user.department_id


def can_view_document(document, user=None) -> bool:
    """Access check for a Document model or a mapping with the same keys."""
    return _can_view(
        document.access_level,
        document.department_id,
        document.owner_user_id,
        user,
    )


def assert_can_view(document: Document, user=None) -> None:
    if not can_view_document(document, user):
        raise KnowledgeAccessError(
            "You do not have permission to view this document. "
            f"It is classified {document.access_level}."
        )


def can_upload_to(department_id: int, user=None) -> bool:
    """Department Employees may only file documents into their own department."""
    user = user or current_user
    if not can_upload(user):
        return False
    if user.role == "Department Employee":
        return user.department_id == department_id
    return True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _uploads_dir() -> str:
    return current_app.config.get(
        "EKBI_UPLOAD_FOLDER",
        os.path.join(current_app.instance_path, "documents"),
    )


def _absolute_path(document: Document) -> str:
    """Resolve a stored relative path to an absolute path inside the upload folder."""
    stored = (document.file_path or "").replace("\\", "/")
    # Strip any legacy prefix such as "backend/" or "uploads/documents/".
    stored = re.sub(r"^(?:backend/)?uploads/documents/", "", stored)
    return os.path.join(_uploads_dir(), os.path.basename(stored))


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return slug[:60] or "document"


def _unique_name(title: str, extension: str) -> str:
    return f"{_slug(title)}-{uuid.uuid4().hex[:8]}.{extension}"


def _read_text(path: str, limit: int = 200_000) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as handle:
            return handle.read(limit)
    except OSError:
        return ""


def _tags_for(document_ids: Iterable[int]) -> dict[int, list[dict]]:
    ids = list(document_ids)
    if not ids:
        return {}
    placeholders = ", ".join(f":id{i}" for i in range(len(ids)))
    params = {f"id{i}": value for i, value in enumerate(ids)}
    rows = _run(
        f"""
        SELECT m.document_id, t.tag_id, t.tag_name
        FROM document_tag_map m
        JOIN document_tags t ON t.tag_id = m.tag_id
        WHERE m.document_id IN ({placeholders})
        ORDER BY t.tag_name
        """,
        params,
    ).mappings()
    grouped: dict[int, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["document_id"], []).append(
            {"tag_id": row["tag_id"], "tag_name": row["tag_name"]}
        )
    return grouped


def _serialise(row, tags: list[dict] | None = None) -> dict:
    """Convert a DB row into the JSON shape used by the portal."""
    item = dict(row)
    item["tags"] = tags or []
    for key in ("created_at", "updated_at", "last_accessed"):
        if isinstance(item.get(key), (datetime, date)):
            item[key] = item[key].isoformat()
    for key in ("effective_date", "retention_until"):
        if isinstance(item.get(key), date):
            item[key] = item[key].isoformat()
    item["size_label"] = _size_label(item.get("file_size_bytes") or 0)
    item["retention_days_left"] = _days_left(item.get("retention_until"))
    return item


def _size_label(num_bytes: int) -> str:
    size = float(num_bytes or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def _days_left(iso_date: str | None) -> int | None:
    if not iso_date:
        return None
    try:
        target = datetime.fromisoformat(str(iso_date)[:10]).date()
    except ValueError:
        return None
    return (target - date.today()).days


# ---------------------------------------------------------------------------
# Search & listing
# ---------------------------------------------------------------------------
def _visible_document_ids() -> list[int] | None:
    """Return the document IDs the current user may see, or None for 'all'."""
    if current_user.role == "Administrator":
        return None
    rows = _run(
        """
        SELECT d.document_id, d.access_level, d.department_id, d.owner_user_id
        FROM documents d
        """
    ).mappings()
    return [
        r["document_id"] for r in rows
        if _can_view(r["access_level"], r["department_id"], r["owner_user_id"])
    ]


def _content_match_ids(term: str) -> set[int]:
    """Full-text search across indexed plain-text attachments."""
    root = _uploads_dir()
    if not os.path.isdir(root):
        return set()
    needle = term.lower()
    matches: set[int] = set()
    rows = _run(
        "SELECT document_id, file_path FROM documents"
    ).mappings()
    for row in rows:
        if _safe_extension(row["file_path"]) not in SEARCHABLE_EXTENSIONS:
            continue
        path = os.path.join(root, os.path.basename(row["file_path"]))
        if os.path.isfile(path) and needle in _read_text(path).lower():
            matches.add(row["document_id"])
    return matches


def search_documents(
    *,
    q: str | None = None,
    category_id: int | None = None,
    department_id: int | None = None,
    access_level: str | None = None,
    lifecycle_status: str | None = None,
    tag: str | None = None,
    sort: str = "recent",
    page: int = 1,
    per_page: int = 12,
    include_content: bool = True,
) -> dict:
    """
    Search the library.

    Metadata matches rank first; content matches are appended. Results are
    always filtered through the access-level policy.
    """
    visible = _visible_document_ids()
    if visible is not None and not visible:
        return {"items": [], "total": 0, "page": page, "per_page": per_page,
                "query": q, "content_matches": 0}

    conditions = ["1 = 1"]
    params: dict = {}

    if visible is not None:
        conditions.append(f"d.document_id IN {tuple(visible) if len(visible) > 1 else '(' + str(visible[0]) + ')'}")

    if category_id:
        conditions.append("d.document_category_id = :category_id")
        params["category_id"] = category_id
    if department_id:
        conditions.append("d.department_id = :department_id")
        params["department_id"] = department_id
    if access_level:
        conditions.append("d.access_level = :access_level")
        params["access_level"] = access_level
    if lifecycle_status:
        conditions.append("d.lifecycle_status = :lifecycle_status")
        params["lifecycle_status"] = lifecycle_status
    if tag:
        conditions.append(
            "d.document_id IN (SELECT m.document_id FROM document_tag_map m "
            "JOIN document_tags t ON t.tag_id = m.tag_id WHERE t.tag_name = :tag)"
        )
        params["tag"] = tag

    content_ids: set[int] = set()
    metadata_conditions = list(conditions)          # filters only, no keyword
    keyword_condition = None
    if q:
        like = f"%{q.lower()}%"
        keyword_condition = (
            "(LOWER(d.title) LIKE :q OR LOWER(COALESCE(d.description, '')) LIKE :q "
            "OR LOWER(d.document_number) LIKE :q "
            "OR d.document_id IN (SELECT m.document_id FROM document_tag_map m "
            "JOIN document_tags t ON t.tag_id = m.tag_id WHERE LOWER(t.tag_name) LIKE :q))"
        )
        conditions.append(keyword_condition)
        params["q"] = like
        if include_content:
            content_ids = _content_match_ids(q)

    order = {
        "recent": "d.updated_at DESC",
        "title": "d.title COLLATE NOCASE ASC",
        "department": "d.department_id, d.title COLLATE NOCASE ASC",
        "retention": "d.retention_until ASC",
    }.get(sort, "d.updated_at DESC")

    def build_sql(where_conditions) -> str:
        return f"""
            SELECT d.document_id, d.document_number, d.title, d.description,
                   d.department_id, dp.department_name, d.document_category_id,
                   dc.category_name, d.owner_user_id,
                   u.first_name || ' ' || u.last_name AS owner_name,
                   d.file_name, d.file_type, d.file_size_bytes, d.version_number,
                   d.lifecycle_status, d.access_level, d.effective_date,
                   d.retention_until, d.created_at, d.updated_at
            FROM documents d
            JOIN departments dp ON dp.department_id = d.department_id
            JOIN document_categories dc ON dc.document_category_id = d.document_category_id
            JOIN users u ON u.user_id = d.owner_user_id
            WHERE {' AND '.join(where_conditions) or '1 = 1'}
        """

    rows = _run(build_sql(conditions) + f" ORDER BY {order}", params).mappings().all()
    row_map = {r["document_id"]: r for r in rows}

    # Add content-only matches the metadata search missed (still policy-filtered:
    # the same access and filter conditions apply, just without the keyword).
    if q and include_content:
        for doc_id in content_ids:
            if doc_id in row_map:
                continue
            extra = _run(
                build_sql(metadata_conditions + ["d.document_id = :extra_id"]),
                {**params, "extra_id": doc_id},
            ).mappings().first()
            if extra:
                row_map[doc_id] = extra

    ordered = list(row_map.values())
    # Content-only matches sort after metadata matches for the same query.
    if q and include_content and content_ids:
        ordered.sort(key=lambda r: 0 if (q.lower() in (r["title"] or "").lower()) else 1)

    total = len(ordered)
    start = (page - 1) * per_page
    page_rows = ordered[start:start + per_page]

    tags = _tags_for([r["document_id"] for r in page_rows])
    items = []
    for r in page_rows:
        item = _serialise(r, tags.get(r["document_id"], []))
        item["may_download"] = _can_view(
            item["access_level"], item["department_id"], item["owner_user_id"]
        )
        items.append(item)
    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": max(1, -(-total // per_page)),
        "query": q,
        "content_matches": len(content_ids),
    }


def get_document(document_id: int) -> dict:
    """Full detail: metadata, tags, versions and access summary."""
    row = _run(
        """
        SELECT d.*, dp.department_name, dc.category_name,
               u.first_name || ' ' || u.last_name AS owner_name,
               (SELECT COUNT(*) FROM document_access_log a WHERE a.document_id = d.document_id) AS access_count,
               (SELECT MAX(a.accessed_at) FROM document_access_log a WHERE a.document_id = d.document_id) AS last_accessed
        FROM documents d
        JOIN departments dp ON dp.department_id = d.department_id
        JOIN document_categories dc ON dc.document_category_id = d.document_category_id
        JOIN users u ON u.user_id = d.owner_user_id
        WHERE d.document_id = :id
        """,
        {"id": document_id},
    ).mappings().first()
    if row is None:
        return {}

    doc = dict(row)
    versions = _run(
        """
        SELECT v.version_id, v.version_number, v.file_name, v.file_size_bytes,
               v.change_notes, v.created_at,
               usr.first_name || ' ' || usr.last_name AS uploaded_by_name
        FROM document_versions v
        JOIN users usr ON usr.user_id = v.uploaded_by_user_id
        WHERE v.document_id = :id
        ORDER BY v.version_number DESC
        """,
        {"id": document_id},
    ).mappings().all()

    result = _serialise(doc, _tags_for([document_id]).get(document_id, []))
    result["versions"] = [_serialise(dict(v)) for v in versions]
    result["may_download"] = _can_view(
        doc["access_level"], doc["department_id"], doc["owner_user_id"]
    )
    return result


def library_stats() -> dict:
    """Headline numbers for the portal header."""
    visible = _visible_document_ids()
    scope_sql = ""
    if visible is not None:
        if not visible:
            return {"total": 0, "public": 0, "department": 0, "restricted": 0,
                    "draft": 0, "approved": 0, "archived": 0,
                    "categories": [], "tags": [], "departments": [],
                    "retention_alerts": 0, "total_size_bytes": 0}
        ids = ", ".join(str(i) for i in visible)
        scope_sql = f"WHERE document_id IN ({ids})"

    rows = _run(
        f"""
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN access_level = 'Public' THEN 1 ELSE 0 END) AS public,
               SUM(CASE WHEN access_level = 'Department' THEN 1 ELSE 0 END) AS department,
               SUM(CASE WHEN access_level = 'Restricted' THEN 1 ELSE 0 END) AS restricted,
               SUM(CASE WHEN lifecycle_status = 'Draft' THEN 1 ELSE 0 END) AS draft,
               SUM(CASE WHEN lifecycle_status = 'Approved' THEN 1 ELSE 0 END) AS approved,
               SUM(CASE WHEN lifecycle_status = 'Archived' THEN 1 ELSE 0 END) AS archived,
               COALESCE(SUM(file_size_bytes), 0) AS total_size_bytes
        FROM documents {scope_sql}
        """
    ).mappings().first()

    categories = _run(
        """
        SELECT dc.document_category_id, dc.category_name, COUNT(d.document_id) AS documents
        FROM document_categories dc
        LEFT JOIN documents d ON d.document_category_id = dc.document_category_id
        {scope}
        GROUP BY dc.document_category_id, dc.category_name
        ORDER BY documents DESC, dc.category_name
        """.format(scope=f"AND d.document_id IN ({', '.join(str(i) for i in visible)})" if visible is not None else "")
    ).mappings().all()

    tags = _run(
        """
        SELECT t.tag_id, t.tag_name, COUNT(m.document_id) AS documents
        FROM document_tags t
        LEFT JOIN document_tag_map m ON m.tag_id = t.tag_id
        GROUP BY t.tag_id, t.tag_name
        ORDER BY documents DESC, t.tag_name
        """
    ).mappings().all()

    departments = _run(
        """
        SELECT dp.department_id, dp.department_name, COUNT(d.document_id) AS documents
        FROM departments dp
        LEFT JOIN documents d ON d.department_id = dp.department_id
        GROUP BY dp.department_id, dp.department_name
        ORDER BY dp.department_name
        """
    ).mappings().all()

    retention = _run(
        f"""
        SELECT COUNT(*) AS alerts FROM documents
        {scope_sql + ' AND ' if scope_sql else 'WHERE '}
        retention_until IS NOT NULL AND retention_until <= date('now', '+90 days')
        """
    ).scalar()

    return {
        "total": rows["total"],
        "public": rows["public"],
        "department": rows["department"],
        "restricted": rows["restricted"],
        "draft": rows["draft"],
        "approved": rows["approved"],
        "archived": rows["archived"],
        "total_size_bytes": rows["total_size_bytes"],
        "categories": [dict(c) for c in categories],
        "tags": [dict(t) for t in tags],
        "departments": [dict(d) for d in departments],
        "retention_alerts": retention,
    }


def access_history(document_id: int | None = None, limit: int = 50) -> list[dict]:
    """Who accessed what, when — the governance trail."""
    sql = """
        SELECT a.access_id, a.document_id, d.document_number, d.title,
               a.user_id, u.first_name || ' ' || u.last_name AS user_name, u.role,
               a.access_type, a.accessed_at, a.ip_address
        FROM document_access_log a
        JOIN documents d ON d.document_id = a.document_id
        JOIN users u ON u.user_id = a.user_id
    """
    params: dict = {}
    if document_id:
        sql += " WHERE a.document_id = :id"
        params["id"] = document_id
    sql += " ORDER BY a.accessed_at DESC LIMIT :limit"
    params["limit"] = limit
    rows = _run(sql, params).mappings().all()
    return [_serialise(dict(r)) for r in rows]


def log_access(document_id: int, access_type: str, ip_address: str | None = None) -> None:
    """Record a view/download/upload event. Never raises — logging must not break reads."""
    try:
        db.session.add(DocumentAccessLog(
            document_id=document_id,
            user_id=current_user.user_id,
            access_type=access_type,
            ip_address=(ip_address or "")[:45] or None,
        ))
        db.session.commit()
    except Exception:  # pragma: no cover - defensive
        db.session.rollback()


# ---------------------------------------------------------------------------
# Upload & versioning
# ---------------------------------------------------------------------------
def _next_document_number() -> str:
    year = date.today().year
    prefix = f"DOC-{year}-"
    row = _run(
        "SELECT document_number FROM documents WHERE document_number LIKE :p "
        "ORDER BY document_number DESC LIMIT 1",
        {"p": f"{prefix}%"},
    ).scalar()
    if not row:
        return f"{prefix}0001"
    try:
        return f"{prefix}{int(row.rsplit('-', 1)[1]) + 1:04d}"
    except (IndexError, ValueError):
        return f"{prefix}0001"


def _apply_tags(document: Document, tag_names: list[str]) -> None:
    """Attach tags, creating any that do not exist yet."""
    for raw in tag_names:
        name = (raw or "").strip()[:50]
        if not name:
            continue
        tag = DocumentTag.query.filter_by(tag_name=name).first()
        if tag is None:
            tag = DocumentTag(tag_name=name)
            db.session.add(tag)
            db.session.flush()
        exists = DocumentTagMap.query.filter_by(
            document_id=document.document_id, tag_id=tag.tag_id
        ).first()
        if exists is None:
            db.session.add(DocumentTagMap(document_id=document.document_id, tag_id=tag.tag_id))


def save_upload(
    *,
    file,
    title: str,
    description: str | None,
    department_id: int,
    category_id: int,
    access_level: str,
    lifecycle_status: str,
    tags: list[str],
    change_notes: str | None,
    existing_document_id: int | None = None,
) -> dict:
    """
    Store an uploaded file as a new document or as a new version of an existing
    one. Returns the serialised document.

    Security: the original filename is never used for storage — a UUID slug is
    generated instead, which prevents path traversal and filename collisions.
    """
    if not can_upload():
        raise KnowledgeAccessError("Your role does not allow uploading documents.")
    if not can_upload_to(department_id):
        raise KnowledgeAccessError(
            "Department Employees may only file documents in their own department."
        )
    if file is None or not (file.filename or "").strip():
        raise ValueError("Choose a file to upload.")
    if not _is_allowed(file.filename):
        raise ValueError(
            "Unsupported file type. Allowed: " + ", ".join(sorted(ALLOWED_EXTENSIONS)) + "."
        )
    if access_level not in ("Public", "Department", "Restricted"):
        raise ValueError("Access level must be Public, Department or Restricted.")
    if lifecycle_status not in ("Draft", "Approved", "Archived"):
        raise ValueError("Lifecycle status must be Draft, Approved or Archived.")
    if not (title or "").strip():
        raise ValueError("A document title is required.")

    content = file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds the 5 MB upload limit.")
    if not content:
        raise ValueError("The uploaded file is empty.")

    extension = _safe_extension(file.filename)
    upload_dir = _uploads_dir()
    os.makedirs(upload_dir, exist_ok=True)
    stored_name = _unique_name(title, extension)
    with open(os.path.join(upload_dir, stored_name), "wb") as handle:
        handle.write(content)

    now = datetime.utcnow()

    if existing_document_id:
        document = Document.query.get(existing_document_id)
        if document is None:
            raise ValueError("The document to version no longer exists.")
        if not can_view_document(document) and document.owner_user_id != current_user.user_id:
            raise KnowledgeAccessError("You may not add versions to a document you cannot access.")
        document.version_number = (document.version_number or 1) + 1
        document.file_name = file.filename
        document.file_path = f"uploads/documents/{stored_name}"
        document.file_type = extension
        document.file_size_bytes = len(content)
        document.updated_at = now
        version_number = document.version_number
        _apply_tags(document, tags)
    else:
        document = Document(
            document_number=_next_document_number(),
            title=title.strip()[:200],
            description=(description or "").strip() or None,
            department_id=department_id,
            document_category_id=category_id,
            owner_user_id=current_user.user_id,
            file_name=file.filename,
            file_path=f"uploads/documents/{stored_name}",
            file_type=extension,
            file_size_bytes=len(content),
            version_number=1,
            lifecycle_status=lifecycle_status,
            access_level=access_level,
            is_current_version=True,
            created_at=now,
            updated_at=now,
        )
        db.session.add(document)
        db.session.flush()          # allocate document_id before using it
        version_number = 1
        _apply_tags(document, tags)

    db.session.add(DocumentVersion(
        document_id=document.document_id,
        version_number=version_number,
        file_name=file.filename,
        file_path=f"uploads/documents/{stored_name}",
        file_size_bytes=len(content),
        uploaded_by_user_id=current_user.user_id,
        change_notes=(change_notes or "").strip() or None,
        created_at=now,
    ))
    db.session.add(DocumentAccessLog(
        document_id=document.document_id,
        user_id=current_user.user_id,
        access_type="Upload",
    ))
    db.session.add(AuditLog(
        user_id=current_user.user_id,
        action="document.upload",
        entity_type="Document",
        entity_id=document.document_id,
        details=f"{document.document_number} v{version_number} — {document.title}",
    ))
    db.session.commit()
    return get_document(document.document_id)


def update_metadata(document_id: int, **fields) -> dict:
    """Update title/description/category/access level/retention on an existing document."""
    document = Document.query.get(document_id)
    if document is None:
        raise ValueError("Document not found.")
    if not can_upload():
        raise KnowledgeAccessError("Your role does not allow editing document metadata.")
    if document.owner_user_id != current_user.user_id and current_user.role not in ("Administrator", "Management"):
        raise KnowledgeAccessError("Only the owner, an Administrator or Management may edit this document.")

    allowed = ("title", "description", "document_category_id", "access_level",
               "lifecycle_status", "retention_until", "department_id")
    for key, value in fields.items():
        if key not in allowed or value is None:
            continue
        if key == "retention_until" and isinstance(value, str):
            try:
                value = datetime.fromisoformat(value).date()
            except ValueError:
                continue
        if key == "access_level" and value not in ("Public", "Department", "Restricted"):
            continue
        if key == "lifecycle_status" and value not in ("Draft", "Approved", "Archived"):
            continue
        setattr(document, key, value)
    document.updated_at = datetime.utcnow()
    db.session.add(AuditLog(
        user_id=current_user.user_id,
        action="document.update",
        entity_type="Document",
        entity_id=document.document_id,
        details=", ".join(sorted(fields)),
    ))
    db.session.commit()
    return get_document(document.document_id)


def categories() -> list[dict]:
    return [dict(r) for r in _run(
        "SELECT document_category_id, category_name, description FROM document_categories ORDER BY category_name"
    ).mappings()]


def tags() -> list[dict]:
    return [dict(r) for r in _run(
        "SELECT tag_id, tag_name FROM document_tags ORDER BY tag_name"
    ).mappings()]
