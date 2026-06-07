from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.models.doping import (
    DopingTestStatus, DopingTestType,
    ApprovalStatus, ApprovalLevel,
    SuspensionStatus
)


class DopingTestBase(BaseModel):
    athlete_id: int
    event_id: Optional[int] = None
    schedule_id: Optional[int] = None
    test_type: DopingTestType


class DopingTestCreate(DopingTestBase):
    pass


class DopingTestResponse(DopingTestBase):
    id: int
    status: DopingTestStatus
    sample_id: Optional[str] = None
    collected_at: Optional[datetime] = None
    test_result: Optional[str] = None
    substances_found: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class DopingApprovalBase(BaseModel):
    doping_test_id: int
    level: ApprovalLevel


class DopingApprovalResponse(DopingApprovalBase):
    id: int
    status: ApprovalStatus
    assigned_to: Optional[int] = None
    assigned_at: datetime
    decided_at: Optional[datetime] = None
    decision_notes: Optional[str] = None
    deadline_at: Optional[datetime] = None
    reminder_sent: bool
    escalated: bool

    class Config:
        from_attributes = True


class SuspensionBase(BaseModel):
    doping_test_id: int
    athlete_id: int
    start_date: datetime
    end_date: Optional[datetime] = None
    duration_days: Optional[int] = None
    reason: Optional[str] = None


class SuspensionResponse(SuspensionBase):
    id: int
    status: SuspensionStatus
    medals_revoked: bool
    results_voided: bool
    created_at: datetime

    class Config:
        from_attributes = True


class LabResultSubmit(BaseModel):
    test_result: str
    substances_found: Optional[str] = None
    lab_report_url: Optional[str] = None


class ApprovalProcess(BaseModel):
    approved: bool
    decision_notes: Optional[str] = None


class RandomTestGenerate(BaseModel):
    event_id: int
    test_type: DopingTestType = DopingTestType.RANDOM
    ratio: Optional[float] = None
