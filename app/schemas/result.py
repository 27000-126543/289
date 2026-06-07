from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

from app.models.result import ResultStatus, FoulType, AdvancementType


class ResultBase(BaseModel):
    event_id: int
    schedule_id: int
    athlete_id: int
    result_value: float
    result_unit: str
    position: int
    registration_id: Optional[int] = None


class ResultCreate(ResultBase):
    recorded_by: int


class ResultResponse(ResultBase):
    id: int
    rank: Optional[int] = None
    status: ResultStatus
    is_pb: bool
    is_sb: bool
    notes: Optional[str] = None
    recorded_at: datetime
    locked: bool

    class Config:
        from_attributes = True


class FoulRecordBase(BaseModel):
    result_id: int
    foul_type: FoulType
    description: str
    auto_detected: bool = False


class FoulRecordCreate(FoulRecordBase):
    detected_by: int


class FoulRecordResponse(FoulRecordBase):
    id: int
    detected_at: datetime
    appealed: bool
    appeal_result: Optional[str] = None

    class Config:
        from_attributes = True


class AdvancementBase(BaseModel):
    result_id: int
    from_round: int
    to_round: int
    to_category_id: Optional[int] = None
    advancement_type: AdvancementType
    qualifier_value: Optional[float] = None


class AdvancementCreate(AdvancementBase):
    generated_by: Optional[int] = None


class AdvancementResponse(AdvancementBase):
    id: int
    advanced: bool
    generated_at: datetime

    class Config:
        from_attributes = True


class AdvancementGenerateRequest(BaseModel):
    from_schedule_id: int
    to_category_id: int
    advancement_type: AdvancementType
    qualifier_count: int = 8
    qualifier_value: Optional[float] = None


class AdvancementListResponse(BaseModel):
    schedule_id: int
    total_advanced: int
    advancements: List[Dict]


class ResultUpdate(BaseModel):
    result_value: Optional[float] = None
    status: Optional[ResultStatus] = None
    notes: Optional[str] = None
