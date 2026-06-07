from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.result import ResultStatus, FoulType
from app.schemas.result import (
    ResultCreate, ResultResponse,
    FoulRecordCreate, FoulRecordResponse,
    AdvancementGenerateRequest, AdvancementResponse,
    AdvancementListResponse, ResultUpdate
)
from app.services.result_service import ResultService

router = APIRouter(prefix="/results", tags=["成绩管理"])


@router.post("/", response_model=ResultResponse)
def create_result(
    result: ResultCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.REFEREE, UserRole.ORGANIZER))
):
    service = ResultService(db)
    try:
        return service.create_result(**result.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/schedule/{schedule_id}", response_model=List[ResultResponse])
def get_schedule_results(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ResultService(db)
    return service.get_schedule_results(schedule_id)


@router.get("/athlete/{athlete_id}", response_model=List[ResultResponse])
def get_athlete_results(
    athlete_id: int,
    event_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ResultService(db)
    return service.get_athlete_results(athlete_id, event_id)


@router.get("/event/{event_id}", response_model=List[ResultResponse])
def get_event_results(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ResultService(db)
    return service.get_event_results(event_id)


@router.get("/{result_id}", response_model=ResultResponse)
def get_result(
    result_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.result import Result
    result = db.query(Result).filter(Result.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="成绩记录不存在")
    return result


@router.put("/{result_id}", response_model=ResultResponse)
def update_result(
    result_id: int,
    result_update: ResultUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.REFEREE, UserRole.ORGANIZER))
):
    service = ResultService(db)
    try:
        return service.update_result(
            result_id=result_id,
            result_value=result_update.result_value,
            status=result_update.status,
            notes=result_update.notes
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/fouls", response_model=FoulRecordResponse)
def add_foul(
    foul: FoulRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.REFEREE))
):
    service = ResultService(db)
    try:
        return service.add_foul(**foul.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{result_id}/fouls", response_model=List[FoulRecordResponse])
def get_result_fouls(
    result_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.result import FoulRecord
    return db.query(FoulRecord).filter(FoulRecord.result_id == result_id).all()


@router.put("/schedule/{schedule_id}/finalize")
def finalize_results(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.REFEREE, UserRole.ORGANIZER))
):
    service = ResultService(db)
    return service.finalize_results(schedule_id)


@router.post("/advancements", response_model=List[AdvancementResponse])
def generate_advancements(
    request: AdvancementGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = ResultService(db)
    try:
        return service.generate_advancements(**request.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/schedule/{schedule_id}/advancements")
def get_advancement_list(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = ResultService(db)
    return service.get_advancement_list(schedule_id)


@router.put("/schedule/{schedule_id}/lock")
def lock_results(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = ResultService(db)
    service.lock_results(schedule_id, current_user.id)
    return {"message": "成绩已锁定"}
