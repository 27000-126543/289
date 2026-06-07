from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Enum, Float, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class ResourceType(str, enum.Enum):
    EQUIPMENT = "equipment"
    PERSONNEL = "personnel"
    FACILITY = "facility"
    MEDICAL = "medical"
    SECURITY = "security"
    OTHER = "other"


class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    IN_USE = "in_use"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class VenueResource(Base):
    __tablename__ = "venue_resources"

    id = Column(Integer, primary_key=True, index=True)
    venue_id = Column(Integer, ForeignKey("venues.id"), nullable=False)
    name = Column(String(200), nullable=False)
    resource_type = Column(Enum(ResourceType), nullable=False)
    description = Column(Text)
    quantity = Column(Integer, default=1)
    available_quantity = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    venue = relationship("Venue", back_populates="resources")
    bookings = relationship("ResourceBooking", back_populates="resource")


class ResourceBooking(Base):
    __tablename__ = "resource_bookings"

    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(Integer, ForeignKey("venue_resources.id"), nullable=False)
    venue_id = Column(Integer, ForeignKey("venues.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"))
    schedule_id = Column(Integer, ForeignKey("schedules.id"))
    booked_by = Column(Integer, ForeignKey("users.id"))
    quantity = Column(Integer, default=1)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    status = Column(Enum(BookingStatus), default=BookingStatus.PENDING)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    resource = relationship("VenueResource", back_populates="bookings")
    venue = relationship("Venue", back_populates="bookings")
    event = relationship("Event")
    schedule = relationship("Schedule")
    booker = relationship("User")
