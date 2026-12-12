from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid

from app.models.job import JobStatus


class JobBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    required_skills: list[str] = Field(default_factory=list)


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, min_length=1)
    required_skills: Optional[list[str]] = None
    status: Optional[JobStatus] = None


class JobResponse(JobBase):
    id: uuid.UUID
    recruiter_id: uuid.UUID
    status: JobStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
    page: int
    page_size: int