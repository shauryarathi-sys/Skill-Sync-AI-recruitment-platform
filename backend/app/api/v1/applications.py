from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import uuid
import os
import aiofiles

from app.core.database import get_db
from app.core.security import get_current_active_user, require_candidate, require_recruiter
from app.core.config import settings
from app.models.user import User
from app.models.job import Job, JobStatus
from app.models.application import Application, ApplicationStatus
from app.schemas.application import ApplicationCreate, ApplicationUpdate, ApplicationResponse, ApplicationDetailResponse
from app.services.resume_parser import parse_resume
from app.services.match_scorer import compute_match_score

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("/", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
async def apply_to_job(
    job_id: uuid.UUID = Form(...),
    resume: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_candidate)
):
    # Validate file type
    if not resume.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Check file size
    content = await resume.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    # Verify job exists and is open
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.OPEN:
        raise HTTPException(status_code=400, detail="Job is not accepting applications")

    # Check if already applied
    result = await db.execute(
        select(Application).where(
            Application.job_id == job_id,
            Application.candidate_id == current_user.id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already applied to this job")

    # Save file
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_ext = os.path.splitext(resume.filename)[1]
    file_name = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, file_name)
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    # Parse resume
    parsed = await parse_resume(file_path)

    # Create application
    application = Application(
        job_id=job_id,
        candidate_id=current_user.id,
        resume_file_path=file_path,
        resume_text=parsed["text"],
        extracted_skills=parsed["skills"],
    )
    db.add(application)
    await db.commit()
    await db.refresh(application)

    # Compute match score (async background task would be better for production)
    match_result = await compute_match_score(application.id, db)
    application.match_score = match_result["match_score"]
    application.skill_gap = match_result["skill_gap"]
    application.requirement_matches = match_result.get("requirement_matches", [])
    await db.commit()
    await db.refresh(application)

    return application


@router.get("/me", response_model=list[ApplicationResponse])
async def get_my_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_candidate)
):
    result = await db.execute(
        select(Application)
        .options(selectinload(Application.job).selectinload(Job.recruiter))
        .where(Application.candidate_id == current_user.id)
        .order_by(Application.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{application_id}", response_model=ApplicationDetailResponse)
async def get_application(
    application_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    result = await db.execute(
        select(Application)
        .options(
            selectinload(Application.job).selectinload(Job.recruiter),
            selectinload(Application.candidate)
        )
        .where(Application.id == application_id)
    )
    application = result.scalar_one_or_none()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    # Authorization: candidate can see own, recruiter can see applications to their jobs, admin sees all
    if current_user.role.value == "candidate" and application.candidate_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    if current_user.role.value == "recruiter" and application.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    return application


@router.patch("/{application_id}/status", response_model=ApplicationResponse)
async def update_application_status(
    application_id: uuid.UUID,
    update: ApplicationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter)
):
    result = await db.execute(
        select(Application).options(selectinload(Application.job)).where(Application.id == application_id)
    )
    application = result.scalar_one_or_none()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    if current_user.role.value != "admin" and application.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    if update.status:
        application.status = update.status

    await db.commit()
    await db.refresh(application)
    return application