import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings
from app.database import SessionLocal
from app.models import Session as AuthSession
from app.security import issue_session


def test_logout_revokes_token_on_server(client, signup, make_client):
    signup(client)
    token = client.cookies.get("access_token")
    assert token

    assert client.post("/api/auth/logout").status_code == 200

    replay = make_client()
    response = replay.get(
        "/api/me",
        headers={"Cookie": f"{settings.cookie_name}={token}"},
    )
    assert response.status_code == 401


def test_fresh_token_is_not_reissued(client, signup):
    signup(client)
    response = client.get("/api/me")
    assert response.status_code == 200
    assert response.cookies.get(settings.cookie_name) is None


def test_token_from_previous_day_is_reissued_and_old_one_revoked(
    client, signup, make_client
):
    user = signup(client, "alice")
    now = datetime.now(timezone.utc)
    old_jti = str(uuid.uuid4())
    old_token = jwt.encode(
        {
            "sub": user["id"],
            "role": "user",
            "type": "access",
            "jti": old_jti,
            "iat": now - timedelta(days=1),
            "exp": now + timedelta(days=1),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    db = SessionLocal()
    try:
        issue_session(db, uuid.UUID(user["id"]), "user", old_token)
    finally:
        db.close()

    old_client = make_client()
    old_client.cookies.set(settings.cookie_name, old_token)
    response = old_client.get("/api/me")
    assert response.status_code == 200
    new_token = response.cookies.get(settings.cookie_name)
    assert new_token
    assert new_token != old_token

    db = SessionLocal()
    try:
        old_session = db.query(AuthSession).filter(AuthSession.jti == old_jti).one()
        assert old_session.revoked is True
        new_jti = jwt.decode(
            new_token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )["jti"]
        assert db.query(AuthSession).filter(AuthSession.jti == new_jti).count() == 1
    finally:
        db.close()

    replay = make_client()
    replay_response = replay.get(
        "/api/me",
        headers={"Cookie": f"{settings.cookie_name}={old_token}"},
    )
    assert replay_response.status_code == 401
