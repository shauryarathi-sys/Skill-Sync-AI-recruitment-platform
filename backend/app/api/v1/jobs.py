from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_recruiter
from app.models.user import User
from app.models.job import Job, JobStatus
from app.schemas.job import JobCreate, JobUpdate, JobResponse, JobListResponse
from app.schemas.application import RecruiterApplicationResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    job_in: JobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter)
):
    job = Job(
        recruiter_id=current_user.id,
        title=job_in.title,
        description=job_in.description,
        required_skills=job_in.required_skills,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return job


@router.get("/", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: JobStatus | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    query = select(Job).options(selectinload(Job.recruiter))

    # Filters
    if status:
        query = query.where(Job.status == status)
    if search:
        query = query.where(or_(
            Job.title.ilike(f"%{search}%"),
            Job.description.ilike(f"%{search}%")
        ))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size).order_by(Job.created_at.desc())
    result = await db.execute(query)
    jobs = result.scalars().all()

    return JobListResponse(jobs=jobs, total=total, page=page, page_size=page_size)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    result = await db.execute(
        select(Job).options(selectinload(Job.recruiter)).where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.patch("/{job_id}", response_model=JobResponse)
async def update_job(
    job_id: str,
    job_in: JobUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter)
):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Check ownership (recruiters can only edit their own jobs, admins can edit any)
    if current_user.role.value != "admin" and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to edit this job")

    update_data = job_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(job, field, value)

    await db.commit()
    await db.refresh(job)
    return job


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter)
):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if current_user.role.value != "admin" and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this job")

    await db.delete(job)
    await db.commit()


@router.get("/{job_id}/applications", response_model=list[RecruiterApplicationResponse])
async def get_job_applications(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter)
):
    # Verify job exists and user owns it
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if current_user.role.value != "admin" and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Get applications with candidate info, ordered by match_score desc
    from app.models.application import Application
    result = await db.execute(
        select(Application)
        .options(selectinload(Application.candidate))
        .where(Application.job_id == job_id)
        .order_by(Application.match_score.desc().nullslast())
    )
    applications = result.scalars().all()

    rows: list[RecruiterApplicationResponse] = []
    for app_ in applications:
        rows.append(
            RecruiterApplicationResponse(
                id=app_.id,
                job_id=app_.job_id,
                candidate_id=app_.candidate_id,
                extracted_skills=app_.extracted_skills,
                match_score=app_.match_score,
                skill_gap=app_.skill_gap,
                requirement_matches=app_.requirement_matches or [],
                status=app_.status,
                created_at=app_.created_at,
                candidate_name=app_.candidate.full_name if app_.candidate else None,
                candidate_email=app_.candidate.email if app_.candidate else None,
            )
        )
    return rows