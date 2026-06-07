from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.athlete import Athlete, AthleteHistory, Registration, RegistrationStatus, SeedGroup
from app.schemas.athlete import (
    AthleteCreate, AthleteResponse,
    AthleteHistoryCreate, AthleteHistoryResponse,
    RegistrationCreate, RegistrationResponse,
    RegistrationReview, QualificationCheckResponse,
    ConsistencyCheckResponse
)
from app.services.registration_service import RegistrationService

router = APIRouter(prefix="/athletes", tags=["运动员管理"])


@router.post("/", response_model=AthleteResponse)
def create_athlete(
    athlete: AthleteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    db_athlete = Athlete(**athlete.model_dump())
    db.add(db_athlete)
    db.commit()
    db.refresh(db_athlete)
    return db_athlete


@router.get("/", response_model=List[AthleteResponse])
def get_athletes(
    skip: int = 0, limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    athletes = db.query(Athlete).filter(Athlete.is_active == True).offset(skip).limit(limit).all()
    return athletes


@router.get("/{athlete_id}", response_model=AthleteResponse)
def get_athlete(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    athlete = db.query(Athlete).filter(Athlete.id == athlete_id).first()
    if not athlete:
        raise HTTPException(status_code=404, detail="运动员不存在")
    return athlete


@router.post("/{athlete_id}/history", response_model=AthleteHistoryResponse)
def add_athlete_history(
    athlete_id: int,
    history: AthleteHistoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER, UserRole.COACH))
):
    history_data = history.model_dump()
    history_data["athlete_id"] = athlete_id
    db_history = AthleteHistory(**history_data)
    db.add(db_history)
    db.commit()
    db.refresh(db_history)
    return db_history


@router.get("/{athlete_id}/history", response_model=List[AthleteHistoryResponse])
def get_athlete_history(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    histories = db.query(AthleteHistory).filter(
        AthleteHistory.athlete_id == athlete_id
    ).order_by(AthleteHistory.event_date.desc()).all()
    return histories


@router.post("/registrations", response_model=RegistrationResponse)
def create_registration(
    registration: RegistrationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER, UserRole.COACH))
):
    service = RegistrationService(db)
    try:
        reg = service.create_registration(
            athlete_id=registration.athlete_id,
            event_id=registration.event_id,
            category_id=registration.category_id
        )
        return reg
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/registrations/{registration_id}", response_model=RegistrationResponse)
def get_registration(
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    registration = db.query(Registration).filter(Registration.id == registration_id).first()
    if not registration:
        raise HTTPException(status_code=404, detail="报名记录不存在")
    return registration


@router.put("/registrations/{registration_id}/review", response_model=RegistrationResponse)
def review_registration(
    registration_id: int,
    review: RegistrationReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = RegistrationService(db)
    try:
        reg = service.review_registration(
            registration_id=registration_id,
            reviewer_id=current_user.id,
            approved=review.approved,
            notes=review.notes
        )
        return reg
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{athlete_id}/registrations", response_model=List[RegistrationResponse])
def get_athlete_registrations(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = RegistrationService(db)
    return service.get_athlete_registrations(athlete_id)


@router.get("/check-qualification/{athlete_id}/{category_id}", response_model=QualificationCheckResponse)
def check_qualification(
    athlete_id: int, category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = RegistrationService(db)
    passed, message, seed_score = service.check_qualification(athlete_id, category_id)
    return {"passed": passed, "message": message, "seed_score": seed_score}


@router.get("/check-consistency/{athlete_id}/{event_id}", response_model=ConsistencyCheckResponse)
def check_consistency(
    athlete_id: int, event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = RegistrationService(db)
    passed, issues = service.check_consistency(athlete_id, event_id)
    return {"passed": passed, "issues": issues}
