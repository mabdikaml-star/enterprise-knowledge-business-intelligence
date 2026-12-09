"""
backend/routes/pages.py
-----------------------
Server-rendered pages for every module (Phase 5).

Each page is a thin shell: the layout, navigation and role checks happen here,
and the page's JavaScript fetches its data from the JSON API.
"""

from functools import wraps

from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

pages_bp = Blueprint("pages", __name__)


def roles_required(*roles):
    """Abort with 403 unless the current user has one of the given roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


@pages_bp.route("/")
def index():
    if current_user.is_authenticated:
        return render_template("dashboard.html")
    return render_template("index.html")


@pages_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# ---------------------------------------------------------------------------
# Business intelligence modules (A–E)
# ---------------------------------------------------------------------------
@pages_bp.route("/sales")
@login_required
def sales():
    return render_template("sales.html")


@pages_bp.route("/inventory")
@login_required
def inventory():
    return render_template("inventory.html")


@pages_bp.route("/suppliers")
@login_required
def suppliers():
    return render_template("suppliers.html")


@pages_bp.route("/financial")
@login_required
def financial():
    return render_template("financial.html")


# ---------------------------------------------------------------------------
# Knowledge & decisions (F–H)
# ---------------------------------------------------------------------------
@pages_bp.route("/knowledge")
@login_required
def knowledge():
    """Knowledge Management Portal (Module F) — Phase 7."""
    return render_template("knowledge.html")


@pages_bp.route("/dss")
@login_required
def dss():
    """Decision Support System (Module G) — Phase 8."""
    return render_template("dss.html")


@pages_bp.route("/reports")
@login_required
def reports():
    """Reports Centre (Module H) — Phase 8."""
    return render_template("reports.html")


# ---------------------------------------------------------------------------
# System administration
# ---------------------------------------------------------------------------
@pages_bp.route("/users")
@login_required
@roles_required("Administrator")
def users():
    return render_template("users.html")


@pages_bp.route("/audit")
@login_required
@roles_required("Administrator", "Management")
def audit():
    return render_template("audit.html")
