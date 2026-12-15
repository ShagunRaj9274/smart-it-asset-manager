"""Test fixtures.

By default tests run against an in-memory SQLite database (zero setup).
Set TEST_DATABASE_URL to run the exact same suite against real PostgreSQL:

    TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/it_asset_test pytest
"""

import os
import sys
from datetime import timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ["DATABASE_URL"] = TEST_DB_URL  # must be set before the app is imported

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
from app.core.timeutils import today_local  # noqa: E402
from app.main import app  # noqa: E402

if TEST_DB_URL.startswith("sqlite"):
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _sqlite_fk_on(dbapi_conn, _):  # enforce FKs like Postgres does
        dbapi_conn.execute("PRAGMA foreign_keys=ON")
else:
    engine = create_engine(TEST_DB_URL)

TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    def _override():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# --------------------------------------------------------------------------- #
# Factories
# --------------------------------------------------------------------------- #
def days(n: int) -> str:
    return (today_local() + timedelta(days=n)).isoformat()


_counter = {"n": 0}


def _next() -> int:
    _counter["n"] += 1
    return _counter["n"]


@pytest.fixture()
def make_employee(client):
    def _make(**overrides):
        n = _next()
        payload = {
            "employee_id": f"EMP-{n:04d}",
            "employee_name": f"Test Person {n}",
            "email": f"person{n}@example.com",
            "department": "Engineering",
            "employment_status": "Active",
        } | overrides
        res = client.post("/employees", json=payload)
        assert res.status_code == 201, res.text
        return res.json()["data"]

    return _make


@pytest.fixture()
def make_asset(client):
    def _make(**overrides):
        n = _next()
        payload = {
            "asset_code": f"AST-T{n:04d}",
            "asset_name": f"Laptop {n}",
            "asset_category": "Laptop",
            "brand": "Dell",
            "model": "Latitude",
            "serial_number": f"SN-{n:06d}",
            "purchase_date": days(-100),
            "purchase_price": "85000.00",
            "warranty_expiry_date": days(600),
        } | overrides
        res = client.post("/assets", json=payload)
        assert res.status_code == 201, res.text
        return res.json()["data"]

    return _make


@pytest.fixture()
def make_subscription(client):
    def _make(**overrides):
        n = _next()
        payload = {
            "subscription_name": f"Tool {n}",
            "service_provider": "Vendor",
            "subscription_category": "Developer Tools",
            "subscription_cost": "10000.00",
            "billing_cycle": "Monthly",
            "subscription_start_date": days(-60),
            "next_renewal_date": days(20),
            "total_licenses": 10,
            "used_licenses": 5,
            "subscription_status": "Active",
            "auto_renewal": True,
        } | overrides
        res = client.post("/subscriptions", json=payload)
        assert res.status_code == 201, res.text
        return res.json()["data"]

    return _make
