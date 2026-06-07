from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

from app.models.event import EventStatus, ScheduleStatus


class EventBase(BaseModel):
    name: str
    description: Optional[str] = None
    start_date: datetime
    end_date: datetime
    location: Optional[str] = None
    max_participants: Optional[int] = None
    qualification_rules: Optional[str] = None
    advancement_rules: Optional[str] = None


class EventCreate(EventBase):
    created_by: Optional[int] = None


class EventResponse(EventBase):
    id: int
    status: EventStatus
    created_at: datetime

    class Config:
        from_attributes = True


class EventCategoryBase(BaseModel):
    name: str
    sport_type: str
    gender: Optional[str] = None
    age_group: Optional[str] = None
    min_qualification_result: Optional[float] = None
    result_unit: str
    estimated_duration: int
    max_participants: Optional[int] = None
    rounds: int = 1


class EventCategoryCreate(EventCategoryBase):
    event_id: int


class EventCategoryResponse(EventCategoryBase):
    id: int
    event_id: int

    class Config:
        from_attributes = True


class VenueBase(BaseModel):
    name: str
    location: Optional[str] = None
    capacity: Optional[int] = None
    sport_types: Optional[str] = None
    has_timing_system: bool = False


class VenueCreate(VenueBase):
    pass


class VenueResponse(VenueBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ScheduleBase(BaseModel):
    event_id: int
    category_id: int
    venue_id: int
    start_time: datetime
    end_time: datetime
    round_number: int = 1
    group_name: Optional[str] = None


class ScheduleCreate(ScheduleBase):
    pass


class ScheduleResponse(ScheduleBase):
    id: int
    status: ScheduleStatus
    has_conflicts: bool
    conflict_notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AlternativeSlot(BaseModel):
    start_time: datetime
    end_time: datetime
    venue_available: bool
    athlete_conflict_count: int


class RescheduleSuggestion(BaseModel):
    current_schedule: Dict
    alternatives: List[AlternativeSlot]
