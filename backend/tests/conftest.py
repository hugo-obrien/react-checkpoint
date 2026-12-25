import os
import re
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.environ.get("DATABASE_URL")
if not TEST_DATABASE_URL:
    raise RuntimeError(
        "Set DATABASE_URL to a test PostgreSQL database, for example "
        "postgresql+psycopg://postgres:postgres@localhost:5433/savings_test"
    )

_url = make_url(TEST_DATABASE_URL)
_db_name = _url.database or ""
if "test" not in _db_name.lower():
    raise RuntimeError("DATABASE_URL database name must contain 'test' to avoid wiping dev data")
if not re.fullmatch(r"[A-Za-z0-9_]+", _db_name):
    raise RuntimeError("DATABASE_URL database name must contain only letters, digits and underscores")

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["COOKIE_SECURE"] = "false"
os.environ["JWT_SECRET"] = "test-secret-key-at-least-32-bytes-long"
os.environ["ADMIN_PASSWORD"] = "admin123"

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient

from app.config import settings
from app.database import engine
from app.main import app


def _ensure_database() -> None:
    admin_url = _url.set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": _db_name},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{_db_name}"'))
    finally:
        admin_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def _database():
    _ensure_database()
    alembic_command.upgrade(AlembicConfig(str(BACKEND_DIR / "alembic.ini")), "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def _clean_tables():
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE records, categories, security_records, securities, "
                "sessions, admins, users RESTART IDENTITY CASCADE"
            )
        )


@pytest.fixture
def make_client():
    clients = []

    def _make():
        client = TestClient(app)
        clients.append(client)
        return client

    yield _make
    for client in clients:
        client.close()


@pytest.fixture
def client(make_client):
    return make_client()


@pytest.fixture
def signup():
    def _signup(client, login="alice", password="secret123"):
        response = client.post("/api/auth/register", json={"login": login, "password": password})
        assert response.status_code == 200, response.text
        return response.json()["user"]

    return _signup


@pytest.fixture
def csrf():
    def _csrf(client):
        token = client.cookies.get(settings.csrf_cookie_name)
        assert token, "csrf cookie is missing"
        return {"X-CSRF-Token": token}

    return _csrf


@pytest.fixture
def create_category(csrf):
    def _create(client, name="Stocks", color="#112233"):
        response = client.post(
            "/api/categories",
            json={"name": name, "color": color},
            headers=csrf(client),
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create


@pytest.fixture
def create_record(csrf):
    def _create(client, category_id, date="2026-01-01", balance=100, deposit=0, withdrawal=0):
        response = client.post(
            "/api/records",
            json={
                "category_id": category_id,
                "date": date,
                "balance": balance,
                "deposit": deposit,
                "withdrawal": withdrawal,
            },
            headers=csrf(client),
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create
