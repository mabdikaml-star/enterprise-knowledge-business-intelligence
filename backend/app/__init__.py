"""
backend/app/__init__.py
-----------------------
EKBI application factory.

    from backend.app import create_app
    app = create_app()

The factory pattern keeps tests simple (each test can build a fresh app with
its own config) and avoids import-time side effects.
"""

import os

from flask import Flask, flash, jsonify, redirect, request, url_for
from flask_login import current_user

from backend.app.config import get_config
from backend.app.extensions import db, init_extensions, login_manager


def create_app(config_object=None, config_name: str | None = None) -> Flask:
    """Create and configure the EKBI Flask application.

    `config_object` may be a config class or (as a convenience) the name of a
    config: create_app("testing").
    """
    if isinstance(config_object, str):
        config_name, config_object = config_object, None

    # Templates and static assets live in frontend/ (see the documented structure)
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    app = Flask(
        __name__,
        template_folder=os.path.join(project_root, "frontend", "templates"),
        static_folder=os.path.join(project_root, "frontend", "static"),
        static_url_path="/static",
    )

    app.config.from_object(config_object or get_config(config_name))

    if app.config["SECRET_KEY"] == "dev-only-change-me-in-production" and not app.config.get("TESTING"):
        import warnings
        warnings.warn(
            "SECRET_KEY is using the development default. "
            "Set SECRET_KEY in .env before deploying.",
            RuntimeWarning,
            stacklevel=2,
        )

    if app.config.get("EKBI_PREVIEW_MODE"):
        app.config["SESSION_COOKIE_SAMESITE"] = "None"
        app.config["SESSION_COOKIE_SECURE"] = True

    init_extensions(app)

    # --- user loader for Flask-Login -------------------------------------
    @login_manager.user_loader
    def load_user(user_id: str):
        from backend.models import User
        return db.session.get(User, int(user_id))

    # --- security headers --------------------------------------------------
    @app.after_request
    def set_security_headers(response):
        """Baseline browser hardening (OWASP Secure Headers Project)."""
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        csp = (
            "default-src 'self'; img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "object-src 'none'; base-uri 'self'"
        )
        if not app.config.get("EKBI_ALLOW_FRAMING"):
            # Clickjacking protection. Development/preview mode permits framing so
            # the app can be embedded in a demo pane; production denies it.
            response.headers.setdefault("X-Frame-Options", "DENY")
            csp += "; frame-ancestors 'none'"
        response.headers.setdefault("Content-Security-Policy", csp)
        if request.path.startswith("/api/"):
            # Analytical data must always be fresh — never served from a cache.
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    # --- error handlers (JSON for /api/*, HTML elsewhere) -----------------
    @login_manager.unauthorized_handler
    def handle_unauthorized():
        if request_is_api():
            return jsonify({
                "success": False,
                "error": {"code": "UNAUTHENTICATED",
                          "message": "Sign in to access this resource."},
            }), 401
        from flask import redirect, url_for
        return redirect(url_for("auth.login"))

    @app.errorhandler(403)
    def handle_403(error):
        if request_is_api():
            return jsonify({
                "success": False,
                "error": {"code": "FORBIDDEN",
                          "message": "You do not have permission to perform this action."},
            }), 403
        return jsonify({"success": False, "error": {"code": "FORBIDDEN",
                                                    "message": "Forbidden"}}), 403

    @app.errorhandler(404)
    def handle_404(error):
        return jsonify({
            "success": False,
            "error": {"code": "NOT_FOUND", "message": "Resource not found."},
        }), 404

    from flask_wtf.csrf import CSRFError

    @app.errorhandler(CSRFError)
    def handle_csrf(error):
        """A stale or missing token usually means the session cookie was not sent."""
        if request_is_api():
            return jsonify({
                "success": False,
                "error": {"code": "CSRF_FAILED",
                          "message": "Your session could not be verified. Reload the page and try again."},
            }), 400
        flash("Your session could not be verified — this usually happens when the page was open "
              "for a long time or the browser blocked a cookie. Please try again.",
              "error")
        return redirect(url_for("auth.login"))

    @app.errorhandler(413)
    def handle_413(error):
        return jsonify({
            "success": False,
            "error": {"code": "PAYLOAD_TOO_LARGE",
                      "message": "The request body exceeds the 6 MB limit."},
        }), 413

    @app.errorhandler(500)
    def handle_500(error):
        return jsonify({
            "success": False,
            "error": {"code": "SERVER_ERROR",
                      "message": "An internal error occurred. Please try again."},
        }), 500

    # --- blueprints -------------------------------------------------------
    from backend.routes.auth import auth_bp
    from backend.routes.api import api_bp
    from backend.routes.dss import dss_bp
    from backend.routes.knowledge import knowledge_bp
    from backend.routes.pages import pages_bp
    from backend.routes.reports import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(dss_bp)
    app.register_blueprint(knowledge_bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(reports_bp)

    # --- CLI: create tables from the models -------------------------------
    @app.cli.command("init-db")
    def init_db_command():
        """Create all tables from the SQLAlchemy models (no sample data)."""
        db.create_all()
        print("Database tables created. Load sample data with:")
        print("    python database/seed/seed_all.py")

    return app


def request_is_api() -> bool:
    """True when the request targets the JSON API."""
    from flask import request
    return request.path.startswith("/api/")
