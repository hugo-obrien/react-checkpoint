import uuid

import pytest

from app.database import SessionLocal
from app.models import Admin
from app.security import hash_password


@pytest.fixture
def admin_row():
    db = SessionLocal()
    try:
        admin = Admin(login="admin", password_hash=hash_password("admin123"))
        db.add(admin)
        db.commit()
        db.refresh(admin)
        return admin
    finally:
        db.close()


def admin_login(client):
    response = client.post(
        "/api/admin/auth/login", json={"login": "admin", "password": "admin123"}
    )
    assert response.status_code == 200, response.text
    return response


def test_admin_login_rejects_wrong_credentials(client, admin_row):
    wrong_password = client.post(
        "/api/admin/auth/login", json={"login": "admin", "password": "wrong"}
    )
    unknown_login = client.post(
        "/api/admin/auth/login", json={"login": "nobody", "password": "admin123"}
    )
    assert wrong_password.status_code == 401
    assert unknown_login.status_code == 401


def test_admin_login_me_and_logout(admin_row, make_client):
    client = make_client()
    login = admin_login(client)
    assert login.json()["admin"]["login"] == "admin"
    assert client.cookies.get("access_token")
    assert client.cookies.get("csrf_token")

    me = client.get("/api/admin/me")
    assert me.status_code == 200
    assert me.json()["login"] == "admin"

    token = client.cookies.get("access_token")
    logout = client.post("/api/admin/auth/logout")
    assert logout.status_code == 200
    assert logout.json() == {"ok": True}
    assert client.cookies.get("access_token") is None
    assert client.get("/api/admin/me").status_code == 401

    replay = make_client()
    response = replay.get("/api/admin/me", headers={"Cookie": f"access_token={token}"})
    assert response.status_code == 401


def test_admin_lists_users_and_sets_password(admin_row, make_client, signup, csrf):
    user_client = make_client()
    user = signup(user_client, "alice", "secret123")
    admin_client = make_client()
    admin_login(admin_client)

    users = admin_client.get("/api/admin/users")
    assert users.status_code == 200
    assert [u["login"] for u in users.json()] == ["alice"]

    changed = admin_client.post(
        f"/api/admin/users/{user['id']}/password",
        json={"new_password": "newpass123"},
        headers=csrf(admin_client),
    )
    assert changed.status_code == 200
    assert changed.json() == {"ok": True}

    fresh = make_client()
    assert fresh.post(
        "/api/auth/login", json={"login": "alice", "password": "secret123"}
    ).status_code == 401
    assert fresh.post(
        "/api/auth/login", json={"login": "alice", "password": "newpass123"}
    ).status_code == 200


def test_admin_set_password_validates_input_and_unknown_user(
    admin_row, make_client, signup, csrf
):
    user_client = make_client()
    signup(user_client, "alice", "secret123")
    admin_client = make_client()
    admin_login(admin_client)

    short = admin_client.post(
        "/api/admin/users/00000000-0000-0000-0000-000000000000/password",
        json={"new_password": "123"},
        headers=csrf(admin_client),
    )
    assert short.status_code == 422

    missing = admin_client.post(
        f"/api/admin/users/{uuid.uuid4()}/password",
        json={"new_password": "newpass123"},
        headers=csrf(admin_client),
    )
    assert missing.status_code == 404


def test_admin_and_user_endpoints_reject_the_other_role(admin_row, make_client, signup):
    user_client = make_client()
    signup(user_client, "alice")
    assert user_client.get("/api/admin/me").status_code == 401
    assert user_client.get("/api/admin/users").status_code == 401

    admin_client = make_client()
    admin_login(admin_client)
    assert admin_client.get("/api/me").status_code == 401
    assert admin_client.get("/api/categories").status_code == 401
    assert admin_client.get("/api/records").status_code == 401
    assert admin_client.get("/api/analytics").status_code == 401
