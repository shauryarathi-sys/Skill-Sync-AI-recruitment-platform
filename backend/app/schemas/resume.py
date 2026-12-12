from pydantic import BaseModel, Field
from typing import Optional
import uuid


class ResumeParseResponse(BaseModel):
    extracted_text: str
    extracted_skills: list[str]
    application_id: uuid.UUID


class MatchScoreResponse(BaseModel):
    match_score: float
    skill_gap: list[str]
    application_id: uuid.UUID