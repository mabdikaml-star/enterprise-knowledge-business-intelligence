# Phase 7 — Knowledge Management Portal

> **Status:** Complete
> **Module:** F — Knowledge Management Portal
> **Deliverables:** Document library · search · upload & versioning · access control · access log

---

## 1. What the portal does

The portal turns the document tables designed in Phase 2 into a working knowledge
repository. It is the operational expression of the IKM framework: knowledge is
**captured once, described properly, classified, versioned, and auditable**.

| Capability | Implementation |
|------------|----------------|
| Browse & filter | `/knowledge` with keyword, category, department, access level, lifecycle status, tag and sort |
| Search | Metadata (title, description, number, tags) **plus** full-text search of `.txt`, `.md` and `.csv` attachments |
| Upload | `POST /api/knowledge/documents` (multipart), with metadata validation and a 5 MB limit |
| Versioning | Uploading against an existing `document_id` creates a new version; earlier versions remain on record |
| Preview | Plain-text attachments are rendered inline in the detail drawer |
| Download | `/api/knowledge/documents/<id>/download`, authorised per document |
| Access control | Public / Department / Restricted, enforced on every request |
| Governance | Every view, download and upload is logged with user, timestamp and IP |

---

## 2. Access-control policy

The role matrix in `01_Requirements_Analysis.md` is the authority. The portal
enforces it at **document level**, not just at page level:

| Access level | Who may view/download |
|--------------|----------------------|
| **Public** | Any authenticated user |
| **Department** | Members of that department, plus Administrator and Management |
| **Restricted** | Administrator, or the document's owner — **Management is deliberately excluded** |

Upload rights: **Administrator, Management and Department Employee**. Analysts
have read-only document access, as the matrix specifies. Department Employees
may only file documents into their **own** department.

Two design decisions are worth stating explicitly, because they are the kind of
thing an examiner will ask about:

1. **A denied document returns 404, not 403.** Responding 403 would confirm that a
   document with that id exists, which is itself an information leak. The portal
   is deliberately indistinguishable from "not found".
2. **Restricted means restricted.** Management gets company-wide read over
   Department-classified documents, but not over Restricted ones. Otherwise the
   classification would be meaningless.

---

## 3. Search design

Search is a two-stage process:

1. **Metadata search** — SQL `LIKE` over title, description, document number and
   tag names, combined with the active filters.
2. **Content search** — the plain-text attachments are scanned for the keyword.
   Documents found only by content are added to the result set, still filtered by
   the same access rules.

Results are ranked so that metadata matches appear before content-only matches.
The UI reports how many results came from file contents, so a user can tell
whether they found a document because of what it *is* or what it *says*.

This is a small, honest implementation of information retrieval: it is not a
search engine, and the documentation says so. For a real deployment the next step
would be SQLite FTS5 or PostgreSQL full-text search — both supported by the same
schema.

---

## 4. Versioning model

```
documents (current pointer: file_path, version_number)
    └── document_versions (v1, v2, … each with its own file and change notes)
```

Uploading a new version:

* stores the file under a fresh name (`<slug>-<uuid8>.<ext>`), never overwriting;
* increments `documents.version_number` and updates the current-file pointer;
* inserts a `document_versions` row with the uploader and change notes;
* writes `document.upload` to the audit trail.

The original filename is never used for storage, which removes both path
traversal and filename-collision risks.

---

## 5. Security measures

| Risk | Control |
|------|---------|
| Path traversal | Storage names are generated server-side (`slug + UUID`); the stored path is never trusted from the client |
| Malicious upload | Extension allow-list (txt, md, csv, pdf, png, jpg, jpeg, docx, xlsx); 5 MB size limit; empty files rejected |
| IDOR / guessed ids | Every document read re-checks permission; denial returns 404 |
| privilege escalation by form | `department_id` is validated against the signed-in user's role, not trusted |
| Missing accountability | View, download and upload are logged; uploads also write to `audit_log` |
| Oversized requests | `MAX_CONTENT_LENGTH` (6 MB) at the Flask level, below the reverse-proxy default |

---

## 6. API reference

| Method & path | Purpose | Roles |
|---------------|---------|-------|
| `GET /api/knowledge/stats` | Library totals, categories, tags, departments, upload rules | all |
| `GET /api/knowledge/documents` | Search/list; params `q, category_id, department_id, access_level, lifecycle_status, tag, sort, page, per_page` | all (policy-filtered) |
| `GET /api/knowledge/documents/<id>` | Metadata, versions, permission flags; logs a View | permitted only |
| `GET /api/knowledge/documents/<id>/content` | Plain-text preview | permitted only |
| `GET /api/knowledge/documents/<id>/download` | File download; logs a Download | permitted only |
| `POST /api/knowledge/documents` | Upload (new document or new version) | Admin, Management, Department Employee (own dept) |
| `PATCH /api/knowledge/documents/<id>` | Update metadata | Owner, Administrator, Management |
| `GET /api/knowledge/access-log` | Access trail (`document_id`, `limit`) | Admin/Management: all; others: own events |

---

## 7. Verification performed

| Check | Result |
|-------|--------|
| Portal page renders for all four roles | ✅ |
| Upload button hidden for Analyst (read-only docs) | ✅ |
| Admin sees all 42 documents; Analyst 13; Warehouse employee 14 | ✅ |
| Restricted document returns 404 for Analyst and Management | ✅ |
| Department employee cannot open another department's document | ✅ |
| Upload creates document + tags + version + audit entry | ✅ |
| Second upload creates v2 with change notes, v1 retained | ✅ |
| Analyst upload refused (403); cross-department upload refused (403) | ✅ |
| `.exe` upload rejected; empty title rejected | ✅ |
| Content search finds a document by text that exists only in the file | ✅ |
| Download and preview authorised per document | ✅ |
| Access trail records views and is scoped by role | ✅ |

**36 Phase 7 tests** in `tests/test_phase7_knowledge.py` (159 tests in the full suite).

---

## 8. Academic note

This phase is where the project's IKM claims become testable. Classification,
metadata, versioning and access logging are not features bolted on for the demo —
they are the mechanisms the IKM literature describes (knowledge capture,
classification, retention, accountability). The 404-instead-of-403 decision and
the "Restricted means restricted" rule are small examples of designing for
information security rather than merely mentioning it.
