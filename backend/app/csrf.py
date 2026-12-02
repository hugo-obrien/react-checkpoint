import secrets
from typing import Optional

from fastapi import Response
from starlette.requests import Request

from .config import settings


def new_csrf_token() -> str:
    return secrets.token_hex(32)


def set_csrf_cookie(response: Response) -> None:
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=new_csrf_token(),
        httponly=False,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path="/",
    )


def csrf_ok(request: Request) -> bool:
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get("x-csrf-token")
    if not cookie_token or not header_token:
        return False
    return secrets.compare_digest(cookie_token, header_token)
