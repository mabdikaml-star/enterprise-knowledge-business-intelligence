"""
backend/routes/reports.py
-------------------------
Reports Centre API (Module H).

GET /api/reports                        catalogue of available reports
GET /api/reports/<code>/download        CSV, Excel or PDF export

Department Employees receive their own department's sales and financial reports;
the scope is derived from the signed-in user, never from a query parameter.
Every download is written to the audit trail.
"""

from flask import Blueprint, request, send_file
from flask_login import current_user, login_required

from backend.app.extensions import db
from backend.models import AuditLog
from backend.services import reports
from backend.utils.responses import api_error, api_ok

reports_bp = Blueprint("reports_api", __name__, url_prefix="/api/reports")


def _department_scope() -> int | None:
    """Department Employees export their own department only."""
    if current_user.role == "Department Employee":
        return current_user.department_id
    return None


@reports_bp.get("")
@login_required
def catalogue():
    items = reports.catalogue()
    scope = _department_scope()
    return api_ok({
        "reports": items,
        "formats": [
            {"id": "csv", "label": "CSV", "hint": "Opens in Excel, smallest file"},
            {"id": "xlsx", "label": "Excel", "hint": "Formatted workbook with filters"},
            {"id": "pdf", "label": "PDF", "hint": "Print-ready, paginated"},
        ],
        "scope": "department" if scope else "company",
        "department": current_user.department.department_name if scope and current_user.department else None,
    })


@reports_bp.get("/<code>/download")
@login_required
def download(code: str):
    fmt = (request.args.get("format") or "csv").lower()
    try:
        payload, mimetype, filename = reports.build(code, fmt, _department_scope())
    except KeyError:
        return api_error(404, "NOT_FOUND", f"Unknown report '{code}'.")
    except ValueError as exc:
        return api_error(400, "BAD_REQUEST", str(exc))

    db.session.add(AuditLog(
        user_id=current_user.user_id,
        action="report.download",
        entity_type="Report",
        details=f"{code} ({fmt})",
        ip_address=(request.remote_addr or "")[:45] or None,
    ))
    db.session.commit()

    import io
    return send_file(
        io.BytesIO(payload),
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename,
        max_age=0,
    )
