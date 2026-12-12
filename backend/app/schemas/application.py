from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid

from app.models.application import ApplicationStatus


class RequirementMatch(BaseModel):
    """Explainable-scoring entry: one job requirement and its evidence."""
    requirement: str
    source: str = "description"  # "required_skill" | "description"
    resume_excerpt: Optional[str] = None
    similarity: float = 0.0
    status: str = "gap"  # "matched" | "gap"


class ApplicationBase(BaseModel):
    job_id: uuid.UUID


class ApplicationCreate(ApplicationBase):
    pass


class ApplicationUpdate(BaseModel):
    status: Optional[ApplicationStatus] = None


class ApplicationResponse(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    candidate_id: uuid.UUID
    resume_file_path: Optional[str] = None
    extracted_skills: list[str] = Field(default_factory=list)
    match_score: Optional[float] = None
    skill_gap: list[str] = Field(default_factory=list)
    requirement_matches: list[RequirementMatch] = Field(default_factory=list)
    status: ApplicationStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RecruiterApplicationResponse(BaseModel):
    """Application as seen by a recruiter, ranked by match score."""
    id: uuid.UUID
    job_id: uuid.UUID
    candidate_id: uuid.UUID
    extracted_skills: list[str] = Field(default_factory=list)
    match_score: Optional[float] = None
    skill_gap: list[str] = Field(default_factory=list)
    requirement_matches: list[RequirementMatch] = Field(default_factory=list)
    status: ApplicationStatus
    created_at: datetime
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None

    class Config:
        from_attributes = True


class ApplicationDetailResponse(ApplicationResponse):
    job: "JobResponse"
    candidate: "UserResponse"

    class Config:
        from_attributes = True


class ApplicationListResponse(BaseModel):
    applications: list[ApplicationResponse]
    total: int
    page: int
    page_size: int


# Forward references
from app.schemas.job import JobResponse
from app.schemas.auth import UserResponse

ApplicationDetailResponse.model_rebuild()
