from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

from app.models.venue_resource import ResourceType, BookingStatus


class VenueResourceBase(BaseModel):
    venue_id: int
    name: str
    resource_type: ResourceType
    description: Optional[str] = None
    quantity: int = 1


class VenueResourceCreate(VenueResourceBase):
    pass


class VenueResourceResponse(VenueResourceBase):
    id: int
    available_quantity: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ResourceBookingBase(BaseModel):
    resource_id: int
    venue_id: int
    start_time: datetime
    end_time: datetime
    quantity: int = 1
    event_id: Optional[int] = None
    schedule_id: Optional[int] = None
    notes: Optional[str] = None


class ResourceBookingCreate(ResourceBookingBase):
    booked_by: int


class ResourceBookingResponse(ResourceBookingBase):
    id: int
    status: BookingStatus
    created_at: datetime

    class Config:
        from_attributes = True


class VenueResourceUpdate(BaseModel):
    name: Optional[str] = None
    quantity: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class BookingSummaryResponse(BaseModel):
    venue_id: int
    period: Dict
    total_resources: int
    total_bookings: int
    resource_usage: Dict
