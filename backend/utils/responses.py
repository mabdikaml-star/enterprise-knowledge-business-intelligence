"""
backend/utils/responses.py
--------------------------
Consistent JSON envelope for every API response.

Success:
    {"success": true, "data": {...}, "generated_at": "..."}

Failure:
    {"success": false, "error": {"code": "FORBIDDEN", "message": "..."}}
"""

from datetime import datetime, timezone

from flask import jsonify


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def api_ok(data=None, status: int = 200, **meta):
    """Return a success envelope. Extra keyword arguments are merged at top level."""
    payload = {"success": True, "data": data, "generated_at": _now()}
    payload.update(meta)
    return jsonify(payload), status


def api_error(status: int, code: str, message: str, details=None):
    """Return a consistent error envelope with the given HTTP status."""
    body = {
        "success": False,
        "error": {"code": code, "message": message},
        "generated_at": _now(),
    }
    if details is not None:
        body["error"]["details"] = details
    return jsonify(body), status
