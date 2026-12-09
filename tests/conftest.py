"""
tests/conftest.py
-----------------
Shared pytest fixtures.

Each test gets its own copy of the seeded SQLite database, so tests never
mutate the development data and always start from the same known state.
"""

import os
import shutil
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app import create_app  # noqa: E402
from backend.app.config import TestingConfig  # noqa: E402

SEED_DB = os.path.join(PROJECT_ROOT, "ekbi.db")

# Demo accounts created by database/seed/seed_all.py
DEMO_ACCOUNTS = {
    "Administrator": ("aisha.kamal@kamal.co.za", "KamalAdmin@2026"),
    "Management": ("thabo.mokoena@kamal.co.za", "KamalManage@2026"),
    "Analyst": ("lerato.molefe@kamal.co.za", "KamalAnalyst@2026"),
    "Department Employee": ("naledi.khumalo@kamal.co.za", "KamalStaff@2026"),
}


@pytest.fixture(scope="session", autouse=True)
def _require_seed():
    """Fail loudly if the sample data has not been loaded."""
    if not os.path.exists(SEED_DB):
        pytest.exit("ekbi.db not found — run `python database/seed/seed_all.py` first")


@pytest.fixture()
def app(tmp_path):
    """A fresh app backed by a private copy of the seeded database."""
    db_copy = tmp_path / "ekbi_test.db"
    shutil.copyfile(SEED_DB, db_copy)

    uploads = tmp_path / "uploads"
    uploads.mkdir()
    # Copy the seeded document bodies so download/preview/content-search tests
    # exercise the real files without touching the development upload folder.
    seeded_uploads = os.path.join(PROJECT_ROOT, "backend", "uploads", "documents")
    if os.path.isdir(seeded_uploads):
        for name in os.listdir(seeded_uploads):
            source = os.path.join(seeded_uploads, name)
            if os.path.isfile(source):
                shutil.copyfile(source, uploads / name)

    class _TestConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_copy}"
        # Uploads go to a throwaway folder so tests never touch the seeded files
        EKBI_UPLOAD_FOLDER = str(uploads)

    application = create_app(_TestConfig)
    yield application

    # Release the SQLite connection so long test runs do not exhaust file handles
    with application.app_context():
        from backend.app.extensions import db
        db.session.remove()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, role: str):
    """Sign in as one of the seeded demo accounts."""
    email, password = DEMO_ACCOUNTS[role]
    return login_email(client, email, password)


def login_email(client, email: str, password: str = "KamalStaff@2026"):
    """Sign in as any seeded account (used to test department scoping)."""
    response = client.post("/auth/login", data={"email": email, "password": password},
                           follow_redirects=True)
    assert response.status_code == 200, f"login failed for {email}"
    return response


def api_get(client, path: str):
    """GET an API endpoint and return (status_code, json body)."""
    response = client.get(path)
    return response.status_code, response.get_json()
