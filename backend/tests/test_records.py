import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.database import SessionLocal
from app.models import Record


def test_records_crud(client, signup, csrf, create_category, create_record):
    user = signup(client, "alice")
    category = create_category(client)

    record = create_record(
        client,
        category["id"],
        date="2026-01-10",
        balance=150,
        deposit=20,
        withdrawal=5,
    )
    assert record["category_id"] == category["id"]
    assert record["owner_id"] == user["id"]
    assert record["date"] == "2026-01-10"
    assert record["balance"] == 150
    assert record["deposit"] == 20
    assert record["withdrawal"] == 5
    assert record["is_deleted"] is False

    listed = client.get("/api/records")
    assert listed.status_code == 200
    assert [r["id"] for r in listed.json()] == [record["id"]]

    updated = client.patch(
        f"/api/records/{record['id']}",
        json={"balance": 200, "deposit": 10},
        headers=csrf(client),
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["balance"] == 200
    assert body["deposit"] == 10
    assert body["withdrawal"] == 5
    assert body["date"] == "2026-01-10"
    assert body["category_id"] == category["id"]

    deleted = client.delete(f"/api/records/{record['id']}", headers=csrf(client))
    assert deleted.status_code == 200
    assert deleted.json() == {"ok": True}
    assert client.get("/api/records").json() == []


def test_record_is_unique_per_date_and_category(
    client, signup, csrf, create_category, create_record
):
    signup(client)
    first_category = create_category(client, "Stocks")
    second_category = create_category(client, "Bonds")

    first = create_record(client, first_category["id"], date="2026-02-01", balance=100)

    duplicate = client.post(
        "/api/records",
        json={
            "category_id": first_category["id"],
            "date": "2026-02-01",
            "balance": 120,
            "deposit": 0,
            "withdrawal": 0,
        },
        headers=csrf(client),
    )
    assert duplicate.status_code == 409

    other_category = create_record(
        client, second_category["id"], date="2026-02-01", balance=50
    )
    movable = create_record(client, second_category["id"], date="2026-02-02", balance=60)

    conflict = client.patch(
        f"/api/records/{movable['id']}",
        json={"category_id": first_category["id"], "date": "2026-02-01"},
        headers=csrf(client),
    )
    assert conflict.status_code == 409

    assert client.delete(f"/api/records/{first['id']}", headers=csrf(client)).status_code == 200
    recreated = client.post(
        "/api/records",
        json={
            "category_id": first_category["id"],
            "date": "2026-02-01",
            "balance": 130,
            "deposit": 0,
            "withdrawal": 0,
        },
        headers=csrf(client),
    )
    assert recreated.status_code == 201
    assert other_category["date"] == "2026-02-01"


def test_record_filters(client, signup, create_category, create_record):
    signup(client)
    first_category = create_category(client, "Stocks")
    second_category = create_category(client, "Bonds")

    first_old = create_record(client, first_category["id"], date="2026-01-01", balance=10)
    first_mid = create_record(client, first_category["id"], date="2026-01-05", balance=20)
    second_mid = create_record(client, second_category["id"], date="2026-01-03", balance=30)

    by_category = client.get("/api/records", params={"category_id": first_category["id"]})
    assert by_category.status_code == 200
    assert [r["id"] for r in by_category.json()] == [first_old["id"], first_mid["id"]]

    by_period = client.get("/api/records", params={"from": "2026-01-02", "to": "2026-01-04"})
    assert [r["id"] for r in by_period.json()] == [second_mid["id"]]

    by_from = client.get("/api/records", params={"from": "2026-01-04"})
    assert [r["id"] for r in by_from.json()] == [first_mid["id"]]

    combined = client.get(
        "/api/records",
        params={"category_id": first_category["id"], "from": "2026-01-02"},
    )
    assert [r["id"] for r in combined.json()] == [first_mid["id"]]


@pytest.mark.parametrize("field", ["balance", "deposit", "withdrawal"])
def test_record_rejects_negative_amounts(
    client, signup, csrf, create_category, create_record, field
):
    signup(client)
    category = create_category(client)
    payload = {
        "category_id": category["id"],
        "date": "2026-01-01",
        "balance": 100,
        "deposit": 10,
        "withdrawal": 5,
    }
    payload[field] = -1
    assert client.post("/api/records", json=payload, headers=csrf(client)).status_code == 422

    valid = create_record(client, category["id"], date="2026-01-02", balance=100)
    patched = client.patch(
        f"/api/records/{valid['id']}",
        json={field: -1},
        headers=csrf(client),
    )
    assert patched.status_code == 422


def test_records_are_isolated_between_users(
    make_client, signup, csrf, create_category, create_record
):
    alice = make_client()
    bob = make_client()
    signup(alice, "alice")
    signup(bob, "bob")
    category = create_category(alice, "Alice stocks")
    record = create_record(alice, category["id"], date="2026-01-10", balance=150)

    assert bob.get("/api/records").json() == []
    assert bob.patch(
        f"/api/records/{record['id']}",
        json={"balance": 999},
        headers=csrf(bob),
    ).status_code == 404
    assert bob.delete(
        f"/api/records/{record['id']}", headers=csrf(bob)
    ).status_code == 404
    assert bob.post(
        "/api/records",
        json={
            "category_id": category["id"],
            "date": "2026-01-11",
            "balance": 100,
            "deposit": 0,
            "withdrawal": 0,
        },
        headers=csrf(bob),
    ).status_code == 404

    assert len(alice.get("/api/records").json()) == 1


def test_record_requires_active_category(client, signup, csrf, create_category):
    signup(client)
    category = create_category(client)
    assert client.delete(
        f"/api/categories/{category['id']}", headers=csrf(client)
    ).status_code == 200

    response = client.post(
        "/api/records",
        json={
            "category_id": category["id"],
            "date": "2026-01-01",
            "balance": 100,
            "deposit": 0,
            "withdrawal": 0,
        },
        headers=csrf(client),
    )
    assert response.status_code == 404


def test_lazy_cleanup_removes_deleted_records_older_than_30_days(
    client, signup, create_category, create_record
):
    user = signup(client)
    category = create_category(client)
    active_old = create_record(
        client,
        category["id"],
        date=str(date.today() - timedelta(days=60)),
        balance=10,
    )

    def insert_record(record_date, is_deleted):
        db = SessionLocal()
        try:
            record = Record(
                date=record_date,
                category_id=category["id"],
                balance=Decimal("5"),
                deposit=Decimal("0"),
                withdrawal=Decimal("0"),
                is_deleted=is_deleted,
                owner_id=uuid.UUID(user["id"]),
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return record.id
        finally:
            db.close()

    expired_id = insert_record(date.today() - timedelta(days=31), True)
    recent_id = insert_record(date.today() - timedelta(days=10), True)

    listed = client.get("/api/records")
    assert listed.status_code == 200
    assert [r["id"] for r in listed.json()] == [active_old["id"]]

    with SessionLocal() as db:
        assert db.get(Record, expired_id) is None
        assert db.get(Record, recent_id) is not None
        assert db.get(Record, active_old["id"]) is not None

    analytics_expired_id = insert_record(date.today() - timedelta(days=35), True)
    assert client.get("/api/analytics").status_code == 200
    with SessionLocal() as db:
        assert db.get(Record, analytics_expired_id) is None
