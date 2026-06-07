from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.doping import DopingTestStatus
from app.schemas.doping import (
    DopingTestCreate, DopingTestResponse,
    DopingApprovalResponse,
    SuspensionResponse,
    LabResultSubmit, ApprovalProcess,
    RandomTestGenerate
)
from app.services.doping_service import DopingService

router = APIRouter(prefix="/doping", tags=["反兴奋剂管理"])


@router.post("/tests/random", response_model=List[DopingTestResponse])
def generate_random_tests(
    request: RandomTestGenerate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.DOCTOR, UserRole.ORGANIZER))
):
    service = DopingService(db)
    return service.generate_random_tests(
        event_id=request.event_id,
        test_type=request.test_type,
        ratio=request.ratio
    )


@router.post("/tests/targeted", response_model=DopingTestResponse)
def generate_targeted_test(
    test: DopingTestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.DOCTOR, UserRole.ORGANIZER))
):
    service = DopingService(db)
    return service.generate_targeted_test(
        athlete_id=test.athlete_id,
        event_id=test.event_id,
        schedule_id=test.schedule_id
    )


@router.get("/tests", response_model=List[DopingTestResponse])
def get_tests(
    event_id: Optional[int] = None,
    athlete_id: Optional[int] = None,
    status: Optional[DopingTestStatus] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = DopingService(db)
    if athlete_id:
        return service.get_athlete_tests(athlete_id)
    elif event_id:
        return service.get_event_tests(event_id, status)
    else:
        from app.models.doping import DopingTest
        query = db.query(DopingTest)
        if status:
            query = query.filter(DopingTest.status == status)
        return query.order_by(DopingTest.created_at.desc()).all()


@router.get("/tests/{test_id}", response_model=DopingTestResponse)
def get_test(
    test_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.doping import DopingTest
    test = db.query(DopingTest).filter(DopingTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="检测记录不存在")
    return test


@router.put("/tests/{test_id}/collect", response_model=DopingTestResponse)
def collect_sample(
    test_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.DOCTOR))
):
    service = DopingService(db)
    try:
        return service.collect_sample(test_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/tests/{test_id}/lab-result", response_model=DopingTestResponse)
def submit_lab_result(
    test_id: int,
    result: LabResultSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.DOCTOR))
):
    service = DopingService(db)
    try:
        return service.submit_lab_result(
            test_id=test_id,
            test_result=result.test_result,
            substances_found=result.substances_found,
            lab_report_url=result.lab_report_url
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/approvals/pending", response_model=List[DopingApprovalResponse])
def get_my_pending_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = DopingService(db)
    return service.get_pending_approvals(current_user.id)


@router.put("/approvals/{approval_id}", response_model=DopingApprovalResponse)
def process_approval(
    approval_id: int,
    approval: ApprovalProcess,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = DopingService(db)
    try:
        return service.process_approval(
            approval_id=approval_id,
            decided_by=current_user.id,
            approved=approval.approved,
            decision_notes=approval.decision_notes
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/approvals/check-timeouts")
def check_timeout_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    service = DopingService(db)
    timed_out, summary = service.check_timeout_approvals()
    return {
        "timed_out_count": len(timed_out),
        "summary": summary,
        "approvals": timed_out
    }


@router.post("/approvals/send-reminders")
def send_reminders(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    service = DopingService(db)
    reminders, summary = service.send_reminders()
    return {
        "reminder_count": len(reminders),
        "summary": summary,
        "approvals": reminders
    }


@router.get("/approvals/{approval_id}/timeline")
def get_approval_timeline(
    approval_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = DopingService(db)
    try:
        return service.get_approval_timeline(approval_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/suspensions/active", response_model=List[SuspensionResponse])
def get_active_suspensions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = DopingService(db)
    return service.get_active_suspensions()


@router.get("/athletes/{athlete_id}/suspended")
def check_athlete_suspension(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = DopingService(db)
    is_suspended = service.is_athlete_suspended(athlete_id)
    return {"athlete_id": athlete_id, "is_suspended": is_suspended}
