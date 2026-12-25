import csv
import io

import pytest


def create_security_record(
    client, csrf, name="SBER", date="2026-03-01", quantity=10, price=100
):
    return client.post(
        "/api/securities/records",
        json={
            "date": date,
            "security_name": name,
            "quantity": quantity,
            "price": price,
        },
        headers=csrf(client),
    )


def get_analytics(client, **params):
    response = client.get("/api/securities/analytics", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def points(points_list):
    return {p["date"]: p["value"] for p in points_list}


def test_security_records_types_and_validation(client, signup, csrf):
    user = signup(client)

    first = create_security_record(client, csrf, "SBER", "2026-03-01", 10, 100)
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["security_name"] == "SBER"
    assert body["quantity"] == 10
    assert body["price"] == 100
    assert body["owner_id"] == user["id"]

    # Existing type is reused regardless of case/whitespace.
    second = create_security_record(client, csrf, " sber ", "2026-03-02", 12, 110)
    assert second.status_code == 201, second.text
    assert second.json()["security_id"] == body["security_id"]
    assert second.json()["security_name"] == "SBER"

    types = client.get("/api/securities/types")
    assert types.status_code == 200
    assert [t["name"] for t in types.json()] == ["SBER"]

    listed = client.get("/api/securities/records")
    assert listed.status_code == 200
    assert [r["date"] for r in listed.json()] == ["2026-03-02", "2026-03-01"]

    duplicate = create_security_record(client, csrf, "SBER", "2026-03-01", 1, 1)
    assert duplicate.status_code == 409

    other = create_security_record(client, csrf, "AAPL", "2026-03-01", 1, 200)
    assert other.status_code == 201
    assert len(client.get("/api/securities/types").json()) == 2

    assert create_security_record(client, csrf, "SBER", "2026-03-03", -1, 100).status_code == 422
    assert create_security_record(client, csrf, "SBER", "2026-03-04", 1, -100).status_code == 422
    assert create_security_record(client, csrf, "   ", "2026-03-05", 1, 100).status_code == 422


def test_security_record_update(client, signup, csrf):
    signup(client)
    sber = create_security_record(client, csrf, "SBER", "2026-03-01", 10, 100)
    assert sber.status_code == 201
    sber_id = sber.json()["id"]
    gazp = create_security_record(client, csrf, "GAZP", "2026-03-01", 5, 200)
    assert gazp.status_code == 201

    updated = client.patch(
        f"/api/securities/records/{sber_id}",
        json={"quantity": 12, "price": 110},
        headers=csrf(client),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["quantity"] == 12
    assert updated.json()["price"] == 110
    assert updated.json()["security_name"] == "SBER"

    conflict = client.patch(
        f"/api/securities/records/{sber_id}",
        json={"date": "2026-03-01", "security_name": "GAZP"},
        headers=csrf(client),
    )
    assert conflict.status_code == 409

    moved = client.patch(
        f"/api/securities/records/{sber_id}",
        json={"date": "2026-03-02", "security_name": "AAPL", "quantity": 3, "price": 150},
        headers=csrf(client),
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["date"] == "2026-03-02"
    assert moved.json()["security_name"] == "AAPL"
    assert moved.json()["quantity"] == 3
    assert "AAPL" in [t["name"] for t in client.get("/api/securities/types").json()]

    assert client.patch(
        f"/api/securities/records/{sber_id}",
        json={"quantity": -1},
        headers=csrf(client),
    ).status_code == 422
    assert client.patch(
        f"/api/securities/records/{sber_id}",
        json={"price": -1},
        headers=csrf(client),
    ).status_code == 422
    assert client.patch(
        f"/api/securities/records/{sber_id}",
        json={"security_name": "   "},
        headers=csrf(client),
    ).status_code == 422
    assert client.patch(
        "/api/securities/records/999999",
        json={"quantity": 1},
        headers=csrf(client),
    ).status_code == 404


def test_security_records_isolated_between_users(make_client, signup, csrf):
    alice = make_client()
    bob = make_client()
    signup(alice, "alice")
    signup(bob, "bob")

    alice_record = create_security_record(alice, csrf, "SBER", "2026-03-01", 10, 100)
    assert alice_record.status_code == 201
    alice_security_id = alice_record.json()["security_id"]

    assert bob.get("/api/securities/records").json() == []
    assert bob.get("/api/securities/types").json() == []
    assert bob.get("/api/securities/analytics").json()["total"] == []

    bob_record = create_security_record(bob, csrf, "SBER", "2026-03-01", 5, 90)
    assert bob_record.status_code == 201
    assert bob_record.json()["security_id"] != alice_security_id

    alice_record_id = alice_record.json()["id"]
    assert bob.patch(
        f"/api/securities/records/{alice_record_id}",
        json={"quantity": 999},
        headers=csrf(bob),
    ).status_code == 404

    assert len(alice.get("/api/securities/records").json()) == 1
    assert len(bob.get("/api/securities/records").json()) == 1


def test_securities_analytics_requires_auth(client):
    assert client.get("/api/securities/analytics").status_code == 401
    assert client.get("/api/securities/records").status_code == 401
    assert client.get("/api/securities/types").status_code == 401
    assert client.get("/api/securities/export").status_code == 401


def test_securities_csv_export(client, signup, csrf):
    signup(client)
    assert create_security_record(client, csrf, "SBER", "2026-03-02", 10, 100).status_code == 201
    assert create_security_record(client, csrf, "GAZP", "2026-03-01", 5, 200).status_code == 201

    response = client.get("/api/securities/export")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert rows == [
        {"date": "2026-03-01", "security_name": "GAZP", "quantity": "5.0000", "price": "200.0000"},
        {"date": "2026-03-02", "security_name": "SBER", "quantity": "10.0000", "price": "100.0000"},
    ]


def upload_csv(client, csrf, content, filename="securities.csv"):
    return client.post(
        "/api/securities/import",
        files={"file": (filename, content.encode("utf-8"), "text/csv")},
        headers=csrf(client),
    )


def test_securities_csv_import_create_and_update(client, signup, csrf):
    signup(client)

    first = upload_csv(
        client,
        csrf,
        "date,security_name,quantity,price\n"
        "2026-04-01,SBER,10,100\n"
        "2026-04-01,GAZP,5,200\n"
        "2026-04-01,sber,11,105\n",
    )
    assert first.status_code == 200, first.text
    assert first.json() == {"created": 2, "updated": 1}

    records = client.get("/api/securities/records").json()
    assert {(r["date"], r["security_name"]): (r["quantity"], r["price"]) for r in records} == {
        ("2026-04-01", "SBER"): (11, 105),
        ("2026-04-01", "GAZP"): (5, 200),
    }

    second = upload_csv(
        client,
        csrf,
        "date,security_name,quantity,price\n"
        "2026-04-01,SBER,12,106\n"
        "2026-04-02,SBER,13,107\n",
    )
    assert second.status_code == 200, second.text
    assert second.json() == {"created": 1, "updated": 1}
    assert len(client.get("/api/securities/records").json()) == 3


def test_securities_csv_import_rejects_invalid_file_without_partial_import(
    client, signup, csrf
):
    signup(client)
    bad_date = upload_csv(
        client,
        csrf,
        "date,security_name,quantity,price\n"
        "2026-04-01,SBER,10,100\n"
        "not-a-date,GAZP,5,200\n",
    )
    assert bad_date.status_code == 422
    assert client.get("/api/securities/records").json() == []
    assert client.get("/api/securities/types").json() == []

    negative = upload_csv(
        client,
        csrf,
        "date,security_name,quantity,price\n2026-04-01,SBER,-1,100\n",
    )
    assert negative.status_code == 422

    missing_header = upload_csv(client, csrf, "date,security_name,quantity\n2026-04-01,SBER,1\n")
    assert missing_header.status_code == 422


def test_securities_analytics_value_flows_and_profit(client, signup, csrf):
    signup(client)
    assert create_security_record(client, csrf, "SBER", "2026-03-01", 10, 100).status_code == 201
    assert create_security_record(client, csrf, "SBER", "2026-03-03", 10, 120).status_code == 201
    assert create_security_record(client, csrf, "SBER", "2026-03-04", 5, 130).status_code == 201
    assert create_security_record(client, csrf, "GAZP", "2026-03-01", 5, 200).status_code == 201
    assert create_security_record(client, csrf, "GAZP", "2026-03-04", 5, 180).status_code == 201

    data = get_analytics(client, **{"from": "2026-03-01", "to": "2026-03-04"})
    assert data["period"]["from"] == "2026-03-01"
    assert data["period"]["to"] == "2026-03-04"

    series = {s["name"]: s for s in data["by_security"]}
    assert set(series) == {"SBER", "GAZP"}
    assert points(series["SBER"]["points"]) == {
        "2026-03-01": pytest.approx(1000),
        "2026-03-02": pytest.approx(1100),
        "2026-03-03": pytest.approx(1200),
        "2026-03-04": pytest.approx(650),
    }
    assert points(series["GAZP"]["points"]) == {
        "2026-03-01": pytest.approx(1000),
        "2026-03-02": pytest.approx(1000 - 100 / 3),
        "2026-03-03": pytest.approx(1000 - 200 / 3),
        "2026-03-04": pytest.approx(900),
    }

    assert points(data["total"]) == {
        "2026-03-01": pytest.approx(2000),
        "2026-03-02": pytest.approx(1100 + 1000 - 100 / 3),
        "2026-03-03": pytest.approx(1200 + 1000 - 200 / 3),
        "2026-03-04": pytest.approx(1550),
    }

    # Cumulative net contributions: first buy qty*price, sale delta is negative.
    # SBER: 1000 -> 1000 -> 1000 -> 1000 - 5*130 = 350.
    # GAZP: 1000 -> 1000 -> 1000 -> 1000.
    assert points(data["flows"]) == {
        "2026-03-01": pytest.approx(2000),
        "2026-03-02": pytest.approx(2000),
        "2026-03-03": pytest.approx(2000),
        "2026-03-04": pytest.approx(1350),
    }
    assert points(data["profit"]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(200 / 3),
        "2026-03-03": pytest.approx(400 / 3),
        "2026-03-04": pytest.approx(200),
    }


def test_securities_analytics_uses_history_before_period(client, signup, csrf):
    signup(client)
    assert create_security_record(client, csrf, "SBER", "2026-02-01", 10, 100).status_code == 201
    assert create_security_record(client, csrf, "SBER", "2026-02-05", 10, 120).status_code == 201

    data = get_analytics(client, **{"from": "2026-02-05", "to": "2026-02-05"})
    assert data["by_security"][0]["name"] == "SBER"
    assert points(data["by_security"][0]["points"]) == {"2026-02-05": pytest.approx(1200)}
    assert points(data["total"]) == {"2026-02-05": pytest.approx(1200)}
    assert points(data["flows"]) == {"2026-02-05": pytest.approx(1000)}
    assert points(data["profit"]) == {"2026-02-05": pytest.approx(200)}


def test_securities_analytics_presets_and_unknown_preset(client, signup):
    signup(client)
    assert client.get("/api/securities/analytics", params={"preset": "nope"}).status_code == 422

    data = get_analytics(client, preset="last_30_days")
    assert data["period"]["preset"] == "last_30_days"
    assert data["total"] == []
    assert data["by_security"] == []
