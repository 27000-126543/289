from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.event import Event, EventCategory, Venue, Schedule, EventStatus, ScheduleStatus
from app.models.athlete import RegistrationStatus
from app.schemas.event import (
    EventCreate, EventResponse,
    EventCategoryCreate, EventCategoryResponse,
    VenueCreate, VenueResponse,
    ScheduleCreate, ScheduleResponse,
    RescheduleSuggestion
)
from app.services.schedule_service import ScheduleService
from app.services.registration_service import RegistrationService

router = APIRouter(prefix="/events", tags=["赛事管理"])


@router.post("/", response_model=EventResponse)
def create_event(
    event: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    event_data = event.model_dump()
    event_data["created_by"] = current_user.id
    db_event = Event(**event_data)
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event


@router.get("/", response_model=List[EventResponse])
def get_events(
    skip: int = 0, limit: int = 100,
    status: Optional[EventStatus] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    query = db.query(Event)
    if status:
        query = query.filter(Event.status == status)
    return query.offset(skip).limit(limit).all()


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="赛事不存在")
    return event


@router.put("/{event_id}/status", response_model=EventResponse)
def update_event_status(
    event_id: int, status: EventStatus,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="赛事不存在")
    event.status = status
    db.commit()
    db.refresh(event)
    return event


@router.post("/{event_id}/categories", response_model=EventCategoryResponse)
def create_event_category(
    event_id: int, category: EventCategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    category_data = category.model_dump()
    category_data["event_id"] = event_id
    db_category = EventCategory(**category_data)
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category


@router.get("/{event_id}/categories", response_model=List[EventCategoryResponse])
def get_event_categories(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    categories = db.query(EventCategory).filter(EventCategory.event_id == event_id).all()
    return categories


@router.get("/{event_id}/registrations")
def get_event_registrations(
    event_id: int,
    status: Optional[RegistrationStatus] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = RegistrationService(db)
    return service.get_event_registrations(event_id, status)


@router.post("/venues", response_model=VenueResponse)
def create_venue(
    venue: VenueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    db_venue = Venue(**venue.model_dump())
    db.add(db_venue)
    db.commit()
    db.refresh(db_venue)
    return db_venue


@router.get("/venues", response_model=List[VenueResponse])
def get_venues(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return db.query(Venue).filter(Venue.is_active == True).all()


@router.get("/venues/{venue_id}", response_model=VenueResponse)
def get_venue(
    venue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    venue = db.query(Venue).filter(Venue.id == venue_id).first()
    if not venue:
        raise HTTPException(status_code=404, detail="场馆不存在")
    return venue


@router.post("/schedules", response_model=ScheduleResponse)
def create_schedule(
    schedule: ScheduleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = ScheduleService(db)
    try:
        return service.create_schedule(**schedule.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{event_id}/schedules", response_model=List[ScheduleResponse])
def get_event_schedules(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ScheduleService(db)
    return service.get_event_schedules(event_id)


@router.get("/schedules/{schedule_id}", response_model=ScheduleResponse)
def get_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="赛程不存在")
    return schedule


@router.put("/schedules/{schedule_id}/confirm", response_model=ScheduleResponse)
def confirm_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = ScheduleService(db)
    try:
        return service.confirm_schedule(schedule_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{event_id}/schedules/auto-generate", response_model=List[ScheduleResponse])
def auto_generate_schedules(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = ScheduleService(db)
    try:
        return service.auto_generate_schedules(event_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/schedules/{schedule_id}/suggest-reschedule")
def suggest_reschedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ScheduleService(db)
    try:
        return service.suggest_reschedule(schedule_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/venues/{venue_id}/schedules", response_model=List[ScheduleResponse])
def get_venue_schedules(
    venue_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ScheduleService(db)
    return service.get_venue_schedules(venue_id, start_date, end_date)


@router.get("/athletes/{athlete_id}/schedules", response_model=List[ScheduleResponse])
def get_athlete_schedules(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ScheduleService(db)
    return service.get_athlete_schedules(athlete_id)
