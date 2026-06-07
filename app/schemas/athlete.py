from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.models.athlete import Gender, RegistrationStatus, SeedGroup


class AthleteBase(BaseModel):
    name: str
    gender: Gender
    birth_date: datetime
    nationality: str
    id_card: str
    team: Optional[str] = None
    coach_id: Optional[int] = None
    height: Optional[float] = None
    weight: Optional[float] = None


class AthleteCreate(AthleteBase):
    user_id: Optional[int] = None


class AthleteResponse(AthleteBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class AthleteHistoryBase(BaseModel):
    event_name: str
    event_date: datetime
    category: str
    result: float
    result_unit: str
    rank: Optional[int] = None
    is_pb: bool = False
    is_sb: bool = False
    location: Optional[str] = None
    notes: Optional[str] = None


class AthleteHistoryCreate(AthleteHistoryBase):
    athlete_id: int


class AthleteHistoryResponse(AthleteHistoryBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class RegistrationCreate(BaseModel):
    athlete_id: int
    event_id: int
    category_id: int


class RegistrationResponse(BaseModel):
    id: int
    athlete_id: int
    event_id: int
    category_id: int
    status: RegistrationStatus
    seed_group: SeedGroup
    seed_score: Optional[float] = None
    submitted_at: datetime
    qualification_passed: Optional[bool] = None
    qualification_notes: Optional[str] = None
    consistency_check_passed: Optional[bool] = None
    consistency_issues: Optional[str] = None
    review_notes: Optional[str] = None

    class Config:
        from_attributes = True


class RegistrationReview(BaseModel):
    approved: bool
    notes: Optional[str] = None


class QualificationCheckResponse(BaseModel):
    passed: bool
    message: str
    seed_score: float


class ConsistencyCheckResponse(BaseModel):
    passed: bool
    issues: List[str]
