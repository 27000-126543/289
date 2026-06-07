from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.venue_resource import ResourceType
from app.schemas.venue import (
    VenueResourceCreate, VenueResourceResponse,
    ResourceBookingCreate, ResourceBookingResponse,
    VenueResourceUpdate, BookingSummaryResponse
)
from app.services.venue_service import VenueService

router = APIRouter(prefix="/venues", tags=["场馆资源管理"])


@router.post("/resources", response_model=VenueResourceResponse)
def create_resource(
    resource: VenueResourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    return service.create_resource(**resource.model_dump())


@router.get("/{venue_id}/resources", response_model=List[VenueResourceResponse])
def get_venue_resources(
    venue_id: int,
    resource_type: Optional[ResourceType] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    return service.get_venue_resources(venue_id, resource_type)


@router.get("/resources/{resource_id}", response_model=VenueResourceResponse)
def get_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.venue_resource import VenueResource
    resource = db.query(VenueResource).filter(VenueResource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    return resource


@router.put("/resources/{resource_id}", response_model=VenueResourceResponse)
def update_resource(
    resource_id: int,
    resource_update: VenueResourceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.update_resource(
            resource_id=resource_id,
            name=resource_update.name,
            quantity=resource_update.quantity,
            description=resource_update.description,
            is_active=resource_update.is_active
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/resources/{resource_id}/availability")
def check_resource_availability(
    resource_id: int,
    start_time: datetime,
    end_time: datetime,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    available, total = service.check_resource_availability(resource_id, start_time, end_time)
    return {
        "resource_id": resource_id,
        "available_quantity": available,
        "total_quantity": total,
        "start_time": start_time,
        "end_time": end_time
    }


@router.post("/bookings", response_model=ResourceBookingResponse)
def create_booking(
    booking: ResourceBookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.book_resource(**booking.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/bookings/{booking_id}", response_model=ResourceBookingResponse)
def get_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.venue_resource import ResourceBooking
    booking = db.query(ResourceBooking).filter(ResourceBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="预订记录不存在")
    return booking


@router.put("/bookings/{booking_id}/confirm", response_model=ResourceBookingResponse)
def confirm_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.confirm_booking(booking_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/bookings/{booking_id}/cancel", response_model=ResourceBookingResponse)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.cancel_booking(booking_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/bookings/{booking_id}/in-use", response_model=ResourceBookingResponse)
def mark_booking_in_use(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.mark_booking_in_use(booking_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/bookings/{booking_id}/complete", response_model=ResourceBookingResponse)
def complete_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.complete_booking(booking_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/resources/{resource_id}/bookings", response_model=List[ResourceBookingResponse])
def get_resource_bookings(
    resource_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    return service.get_resource_bookings(resource_id, start_date, end_date)


@router.get("/events/{event_id}/bookings", response_model=List[ResourceBookingResponse])
def get_event_resource_bookings(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    return service.get_event_resource_bookings(event_id)


@router.get("/schedules/{schedule_id}/bookings", response_model=List[ResourceBookingResponse])
def get_schedule_bookings(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    return service.get_schedule_bookings(schedule_id)


@router.post("/schedules/{schedule_id}/auto-allocate")
def auto_allocate_resources(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        bookings = service.auto_allocate_resources_for_schedule(schedule_id)
        return {"allocated_count": len(bookings), "bookings": bookings}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{venue_id}/booking-summary")
def get_venue_booking_summary(
    venue_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    return service.get_venue_booking_summary(venue_id, start_date, end_date)


@router.put("/schedules/{schedule_id}/update-resource-allocation")
def update_resource_allocation_by_status(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.update_resource_allocation_by_schedule_status(schedule_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/events/{event_id}/dynamic-adjust")
def dynamic_adjust_event_resources(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.dynamic_adjust_resources(event_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{venue_id}/resource-forecast")
def get_resource_usage_forecast(
    venue_id: int,
    hours: int = 24,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    return service.get_resource_usage_forecast(venue_id, hours)


@router.post("/schedules/{schedule_id}/reallocate-resources")
def reallocate_resources_on_conflict(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZER))
):
    service = VenueService(db)
    try:
        return service.reallocate_resources_on_conflict(schedule_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/schedules/{schedule_id}/resource-status")
def get_schedule_resource_status(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = VenueService(db)
    try:
        return service.get_schedule_resource_status(schedule_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
