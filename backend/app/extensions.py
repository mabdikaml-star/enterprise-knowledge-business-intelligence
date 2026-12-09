"""
backend/app/extensions.py
-------------------------
Shared extension instances.

They are created here uninitialised and attached to the app inside
`create_app()`. This pattern avoids circular imports between the app factory,
the models and the routes.
"""

from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

# Where Flask-Login redirects unauthenticated browser requests
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"


def init_extensions(app):
    """Attach every extension to the given Flask app."""
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
