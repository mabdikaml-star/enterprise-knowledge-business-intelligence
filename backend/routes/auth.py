"""
backend/routes/auth.py
----------------------
Session authentication: login, logout and the login page.

Passwords are verified with Werkzeug's PBKDF2 check against the hash stored by
the Phase 3 seed. A successful login writes an entry to the audit log
(governance requirement) and records `last_login_at`.
"""

from datetime import datetime, timezone

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from backend.app.extensions import db
from backend.models import AuditLog, User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _client_ip() -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "unknown"


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("pages.dashboard"))

    error = None
    email = ""

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = User.query.filter(db.func.lower(User.email) == email).first()

        if user and user.check_password(password):
            if not user.is_active:
                error = "This account has been deactivated. Contact the administrator."
            else:
                login_user(user, remember=bool(request.form.get("remember")))
                user.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
                db.session.add(AuditLog(
                    user_id=user.user_id,
                    action="LOGIN",
                    entity_type="User",
                    entity_id=user.user_id,
                    details=f"Successful login for {user.email}",
                    ip_address=_client_ip(),
                ))
                db.session.commit()
                next_url = request.args.get("next")
                # Only allow relative redirects (prevents open-redirect attacks)
                if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                    return redirect(next_url)
                return redirect(url_for("pages.dashboard"))
        else:
            error = "Invalid email or password."
            db.session.add(AuditLog(
                user_id=None,
                action="LOGIN_FAILED",
                entity_type="User",
                details=f"Failed login attempt for {email or 'unknown'}",
                ip_address=_client_ip(),
            ))
            db.session.commit()

    return render_template("auth/login.html", error=error, email=email,
                           demo_login=bool(current_app.config.get("DEBUG")))


@auth_bp.route("/demo-login")
def demo_login():
    """
    Development convenience: sign in as the seeded Administrator.

    Only available when DEBUG is on (the preview/demo environment). In production
    this route does not exist — it returns 404 — so it can never be used as a
    back door into a real deployment.
    """
    if not current_app.config.get("DEBUG"):
        abort(404)

    user = User.query.filter_by(email="aisha.kamal@kamal.co.za").first()
    if user is None:
        flash("The demo account is missing — run the seed script first.", "error")
        return redirect(url_for("auth.login"))

    login_user(user)
    user.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.add(AuditLog(
        user_id=user.user_id,
        action="DEMO_LOGIN",
        entity_type="User",
        entity_id=user.user_id,
        details="One-click demo sign-in (development only)",
        ip_address=_client_ip(),
    ))
    db.session.commit()
    return redirect(url_for("pages.dashboard"))


@auth_bp.route("/logout")
@login_required
def logout():
    db.session.add(AuditLog(
        user_id=current_user.user_id,
        action="LOGOUT",
        entity_type="User",
        entity_id=current_user.user_id,
        details=f"Logout for {current_user.email}",
        ip_address=_client_ip(),
    ))
    db.session.commit()
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
