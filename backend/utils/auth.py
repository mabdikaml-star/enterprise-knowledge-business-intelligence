"""
backend/utils/auth.py
---------------------
Role-based access control helpers.

The permission matrix comes from documentation/01_Requirements_Analysis.md:

| Capability                          | Admin | Management | Analyst | Employee      |
|-------------------------------------|:-----:|:----------:|:-------:|:-------------:|
| Executive dashboard / sales / finance|  yes  |    yes     |   yes   | own dept only |
| Inventory & supplier data           |  yes  |    yes     |   yes   | read-only     |
| Decision support                    |  yes  |    yes     |   yes   | view only     |
| Reports                             |  yes  |    yes     |   yes   | own dept      |
| Manage users & roles                |  yes  |     —      |    —    |      —        |
| Audit log                           |  yes  |  summary   |    —    |      —        |
"""

from functools import wraps

from flask_login import current_user

from backend.utils.responses import api_error

# Roles that may read company-wide analytical data
ANALYST_ROLES = ("Administrator", "Management", "Analyst")
# Roles that may read operational data (inventory, suppliers)
OPERATIONAL_ROLES = ("Administrator", "Management", "Analyst", "Department Employee")
# Roles that may manage users and roles
ADMIN_ROLES = ("Administrator",)


def role_required(*roles):
    """Decorator: require an authenticated user with one of the given roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return api_error(401, "UNAUTHENTICATED",
                                 "Sign in to access this resource.")
            if current_user.role not in roles:
                return api_error(
                    403, "FORBIDDEN",
                    f"This action requires one of: {', '.join(roles)}. "
                    f"You are signed in as {current_user.role}.",
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def analyst_required(fn):
    """Shortcut for the three analytical roles."""
    return role_required(*ANALYST_ROLES)(fn)


def admin_required(fn):
    """Shortcut for Administrator-only endpoints."""
    return role_required(*ADMIN_ROLES)(fn)


def department_scope():
    """
    Return the department_id a user is restricted to, or None when unrestricted.

    Department Employees see only their own department's sales and financial
    data; every other role sees the whole company.
    """
    if current_user.is_authenticated and current_user.role == "Department Employee":
        return current_user.department_id
    return None


def can_manage_users(user=None) -> bool:
    user = user or current_user
    return bool(user and user.is_authenticated and user.role in ADMIN_ROLES)
