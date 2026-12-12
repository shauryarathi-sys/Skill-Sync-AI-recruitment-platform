from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import require_admin
from app.models.user import User
from app.models.job import Job
from app.models.application import Application
from app.schemas.auth import UserResponse
from app.schemas.job import JobResponse

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()


@router.get("/jobs", response_model=list[JobResponse])
async def list_all_jobs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(Job).order_by(Job.created_at.desc()))
    return result.scalars().all()


@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    users_total = await db.scalar(select(func.count()).select_from(User))
    jobs_total = await db.scalar(select(func.count()).select_from(Job))
    applications_total = await db.scalar(select(func.count()).select_from(Application))
    return {
        "users_total": users_total,
        "jobs_total": jobs_total,
        "applications_total": applications_total,
    }
