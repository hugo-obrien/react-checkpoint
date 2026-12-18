def test_get_api_sets_csrf_cookie(client):
    response = client.get("/api/categories")
    assert response.status_code == 401
    assert client.cookies.get("csrf_token")


def test_mutating_request_without_csrf_header_returns_403(client, signup):
    signup(client)
    response = client.post("/api/categories", json={"name": "Stocks", "color": "#112233"})
    assert response.status_code == 403
    assert response.json()["detail"] == "CSRF token is missing or invalid"


def test_mutating_request_with_wrong_csrf_header_returns_403(client, signup):
    signup(client)
    response = client.post(
        "/api/categories",
        json={"name": "Stocks", "color": "#112233"},
        headers={"X-CSRF-Token": "wrong"},
    )
    assert response.status_code == 403


def test_mutating_request_with_valid_csrf_header_passes(client, signup, csrf):
    signup(client)
    response = client.post(
        "/api/categories",
        json={"name": "Stocks", "color": "#112233"},
        headers=csrf(client),
    )
    assert response.status_code == 201


def test_auth_entry_points_are_exempt_from_csrf(make_client, signup):
    first = make_client()
    register = first.post("/api/auth/register", json={"login": "alice", "password": "secret123"})
    assert register.status_code == 200
    assert first.post("/api/auth/logout").status_code == 200

    second = make_client()
    login = second.post("/api/auth/login", json={"login": "alice", "password": "secret123"})
    assert login.status_code == 200
    assert second.post("/api/auth/logout").status_code == 200
