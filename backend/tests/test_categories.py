from datetime import date


def test_categories_crud(client, signup, csrf, create_category):
    user = signup(client, "alice")
    created = create_category(client, "Stocks", "#112233")
    assert created["name"] == "Stocks"
    assert created["color"] == "#112233"
    assert created["owner_id"] == user["id"]
    assert created["is_deleted"] is False

    listed = client.get("/api/categories")
    assert listed.status_code == 200
    assert [c["id"] for c in listed.json()] == [created["id"]]

    updated = client.patch(
        f"/api/categories/{created['id']}",
        json={"name": "Bonds"},
        headers=csrf(client),
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Bonds"
    assert updated.json()["color"] == "#112233"

    deleted = client.delete(f"/api/categories/{created['id']}", headers=csrf(client))
    assert deleted.status_code == 200
    assert deleted.json() == {"ok": True}
    assert client.get("/api/categories").json() == []

    restored = client.post(f"/api/categories/{created['id']}/restore", headers=csrf(client))
    assert restored.status_code == 200
    assert restored.json() == {"ok": True}
    listed = client.get("/api/categories").json()
    assert [c["id"] for c in listed] == [created["id"]]
    assert listed[0]["name"] == "Bonds"


def test_category_validation(client, signup, csrf):
    signup(client)
    bad_color = client.post(
        "/api/categories",
        json={"name": "Stocks", "color": "red"},
        headers=csrf(client),
    )
    empty_name = client.post(
        "/api/categories",
        json={"name": "", "color": "#112233"},
        headers=csrf(client),
    )
    assert bad_color.status_code == 422
    assert empty_name.status_code == 422


def test_category_delete_soft_deletes_records_and_restore_brings_them_back(
    client, signup, csrf, create_category, create_record
):
    signup(client)
    category = create_category(client)
    record = create_record(
        client, category["id"], date=date.today().isoformat(), balance=150
    )

    assert client.delete(f"/api/categories/{category['id']}", headers=csrf(client)).status_code == 200
    assert client.get("/api/records").json() == []

    assert client.post(
        f"/api/categories/{category['id']}/restore", headers=csrf(client)
    ).status_code == 200
    records = client.get("/api/records").json()
    assert [r["id"] for r in records] == [record["id"]]


def test_categories_are_isolated_between_users(make_client, signup, csrf, create_category):
    alice = make_client()
    bob = make_client()
    signup(alice, "alice")
    signup(bob, "bob")
    category = create_category(alice, "Alice stocks", "#112233")

    assert bob.get("/api/categories").json() == []
    assert bob.patch(
        f"/api/categories/{category['id']}",
        json={"name": "Hacked"},
        headers=csrf(bob),
    ).status_code == 404
    assert bob.delete(
        f"/api/categories/{category['id']}", headers=csrf(bob)
    ).status_code == 404
    assert bob.post(
        f"/api/categories/{category['id']}/restore", headers=csrf(bob)
    ).status_code == 404

    alice_categories = alice.get("/api/categories").json()
    assert [c["name"] for c in alice_categories] == ["Alice stocks"]
