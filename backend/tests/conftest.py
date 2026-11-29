import os
import sys
from pathlib import Path

# Configure a dedicated SQLite test database BEFORE importing the app,
# so tests never touch the development PostgreSQL instance.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_TEST_DB_PATH = _BACKEND_DIR / ".test_netshield.db"
if _TEST_DB_PATH.exists():
    _TEST_DB_PATH.unlink()
os.environ["NETSHIELD_DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ["NETSHIELD_ENVIRONMENT"] = "test"

sys.path.insert(0, str(_BACKEND_DIR))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db():
    from db.base import SessionLocal

    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="session")
def admin_token(client):
    res = client.post("/login", json={"email": "admin@gmail.com", "password": "admin123"})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture(scope="session")
def analyst_token(client):
    res = client.post("/login", json={"email": "rahul@gmail.com", "password": "123456"})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture()
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture()
def analyst_headers(analyst_token):
    return {"Authorization": f"Bearer {analyst_token}"}
