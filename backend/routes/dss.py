"""
backend/routes/dss.py
----------------------
Decision Support System API (Module G).

GET /api/dss/recommendations   prioritised findings with evidence and actions
GET /api/dss/rules             the rulebook (transparency: how each finding is made)
"""

from flask import Blueprint
from flask_login import login_required

from backend.services import dss
from backend.utils.auth import OPERATIONAL_ROLES, role_required
from backend.utils.responses import api_ok

dss_bp = Blueprint("dss_api", __name__, url_prefix="/api/dss")


@dss_bp.get("/recommendations")
@login_required
@role_required(*OPERATIONAL_ROLES)
def recommendations():
    """Every role may view the DSS; the permission matrix calls it 'view only'."""
    payload = dss.recommendations()
    return api_ok(payload)


@dss_bp.get("/rules")
@login_required
def rules():
    """The rulebook, including the thresholds currently in force."""
    return api_ok({
        "rules": dss.rule_definitions(),
        "thresholds": dss.THRESHOLDS,
    })
