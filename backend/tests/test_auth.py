def test_register_returns_user_and_sets_cookies(client):
    response = client.post("/api/auth/register", json={"login": "alice", "password": "secret123"})
    assert response.status_code == 200
    user = response.json()["user"]
    assert user["login"] == "alice"
    assert user["id"]
    assert user["created_at"]

    assert client.cookies.get("access_token")
    assert client.cookies.get("csrf_token")
    set_cookies = response.headers.get_list("set-cookie")
    auth_cookie = next(c for c in set_cookies if c.startswith("access_token="))
    assert "httponly" in auth_cookie.lower()
    assert "samesite=lax" in auth_cookie.lower()


def test_register_duplicate_login_returns_409(client, signup):
    signup(client, "alice")
    response = client.post("/api/auth/register", json={"login": "alice", "password": "other123"})
    assert response.status_code == 409


def test_register_validates_input(client):
    short_login = client.post("/api/auth/register", json={"login": "ab", "password": "secret123"})
    short_password = client.post("/api/auth/register", json={"login": "alice", "password": "123"})
    assert short_login.status_code == 422
    assert short_password.status_code == 422


def test_login_accepts_correct_credentials_and_rejects_wrong_password(make_client, signup):
    first = make_client()
    signup(first, "alice", "secret123")
    second = make_client()

    wrong = second.post("/api/auth/login", json={"login": "alice", "password": "wrong"})
    assert wrong.status_code == 401

    unknown = second.post("/api/auth/login", json={"login": "nobody", "password": "secret123"})
    assert unknown.status_code == 401

    ok = second.post("/api/auth/login", json={"login": "alice", "password": "secret123"})
    assert ok.status_code == 200
    assert ok.json()["user"]["login"] == "alice"
    assert second.cookies.get("access_token")
    assert second.get("/api/me").status_code == 200


def test_me_requires_auth(client, signup):
    assert client.get("/api/me").status_code == 401

    user = signup(client, "alice")
    response = client.get("/api/me")
    assert response.status_code == 200
    assert response.json() == user


def test_logout_clears_cookies(client, signup):
    signup(client)
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert client.cookies.get("access_token") is None
    assert client.cookies.get("csrf_token") is None


def test_change_password_requires_old_password(client, signup, csrf, make_client):
    signup(client, "alice", "secret123")

    wrong = client.post(
        "/api/auth/change-password",
        json={"old_password": "wrong", "new_password": "newpass123"},
        headers=csrf(client),
    )
    assert wrong.status_code == 400

    ok = client.post(
        "/api/auth/change-password",
        json={"old_password": "secret123", "new_password": "newpass123"},
        headers=csrf(client),
    )
    assert ok.status_code == 200
    assert ok.json() == {"ok": True}

    fresh = make_client()
    assert fresh.post(
        "/api/auth/login", json={"login": "alice", "password": "secret123"}
    ).status_code == 401
    assert fresh.post(
        "/api/auth/login", json={"login": "alice", "password": "newpass123"}
    ).status_code == 200


def test_change_password_validates_new_password(client, signup, csrf):
    signup(client)
    response = client.post(
        "/api/auth/change-password",
        json={"old_password": "secret123", "new_password": "123"},
        headers=csrf(client),
    )
    assert response.status_code == 422
