import base64
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .csrf import csrf_ok, set_csrf_cookie
from .routers import admin, analytics, auth, categories, me, records, securities

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(categories.router)
api_router.include_router(records.router)
api_router.include_router(analytics.router)
api_router.include_router(securities.router)
api_router.include_router(admin.router)
app.include_router(api_router)


# Paths exempt from CSRF (auth entry points until the token is available).
CSRF_EXEMPT_PATHS = {
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/logout",
    "/api/admin/auth/login",
    "/api/admin/auth/logout",
}

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def csrf_middleware(request: Request, call_next):
    # Ensure the SPA always has a csrf_token cookie (double-submit).
    if request.method == "GET" and request.url.path.startswith("/api"):
        response = await call_next(request)
        if settings.csrf_cookie_name not in request.cookies:
            set_csrf_cookie(response)
        return response

    # Enforce double-submit CSRF on mutating API requests (except auth entry points).
    if request.method in MUTATING_METHODS and request.url.path.startswith("/api"):
        if request.url.path not in CSRF_EXEMPT_PATHS and not csrf_ok(request):
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF token is missing or invalid"},
            )

    return await call_next(request)


# Dev-only: serve the built SPA from the separate Vite dev server is not needed,
# but in docker (single app container) FastAPI serves the compiled frontend.
# The SPA fallback must come AFTER the API router so /api/* is not swallowed.
if settings.spa_dist_dir is not None:
    spa_dir = Path(settings.spa_dist_dir)
    if spa_dir.exists():

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str):
            # Serve static asset directly; anything else (React Router path) -> index.html.
            asset = spa_dir / full_path
            if full_path and asset.is_file():
                return FileResponse(asset)
            index = spa_dir / "index.html"
            if index.is_file():
                return FileResponse(index)
            raise HTTPException(status_code=404, detail="Not found")
