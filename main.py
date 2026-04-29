from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api.routes import actions, admin, auth, dashboard, integrations, meetings
from app.core.config import settings

if settings.app_env.lower() == "production" and settings.jwt_secret == "change-me-in-env":
    raise RuntimeError("JWT_SECRET must be configured in production")

app = FastAPI(title=settings.app_name, version="1.0.0")

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, lambda _, exc: {"detail": str(exc)})
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(meetings.router)
app.include_router(actions.router)
app.include_router(dashboard.router)
app.include_router(admin.router)
app.include_router(integrations.router)


@app.get("/health")
def health():
    return {"status": "ok"}
