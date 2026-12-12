from app.api.v1.auth import router as auth_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.applications import router as applications_router
from app.api.v1.admin import router as admin_router

__all__ = ["auth_router", "jobs_router", "applications_router", "admin_router"]
