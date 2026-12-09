"""
backend/models/organisation.py
-------------------------------
Organisation domain: departments and users (employees).

These mirror the Phase 2 schema exactly — same table names, column names and
constraints — so the Flask app reads the seeded database without translation.
"""

from flask_login import UserMixin
from werkzeug.security import check_password_hash

from backend.app.extensions import db


class Department(db.Model):
    __tablename__ = "departments"

    department_id = db.Column(db.Integer, primary_key=True)
    department_name = db.Column(db.String(100), nullable=False, unique=True)
    department_code = db.Column(db.String(20), nullable=False, unique=True)
    description = db.Column(db.Text)
    # Circular reference: departments.manager_id -> users.user_id.
    # use_alter=True lets SQLAlchemy create the tables in either order.
    manager_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id", use_alter=True, name="fk_department_manager"),
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    users = db.relationship("User", backref="department", foreign_keys="User.department_id")

    def __repr__(self):
        return f"<Department {self.department_code} {self.department_name}>"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    employee_number = db.Column(db.String(20), nullable=False, unique=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.department_id"), nullable=False)
    phone = db.Column(db.String(20))
    # Overrides UserMixin.is_active so Flask-Login respects the database flag
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    last_login_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    # ---- Flask-Login -----------------------------------------------------
    def get_id(self) -> str:
        return str(self.user_id)

    # ---- Authentication --------------------------------------------------
    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored PBKDF2 hash."""
        return check_password_hash(self.password_hash, password)

    # ---- Convenience -----------------------------------------------------
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def is_admin(self) -> bool:
        return self.role == "Administrator"

    def to_dict(self) -> dict:
        """JSON-safe representation used by /api/me."""
        return {
            "user_id": self.user_id,
            "employee_number": self.employee_number,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "department_id": self.department_id,
            "department": self.department.department_name if self.department else None,
            "department_code": self.department.department_code if self.department else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
        }

    def __repr__(self):
        return f"<User {self.employee_number} {self.email}>"
