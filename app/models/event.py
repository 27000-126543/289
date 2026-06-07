from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Enum, Float, Text, Time
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class EventStatus(str, enum.Enum):
    DRAFT = "draft"
    REGISTRATION_OPEN = "registration_open"
    REGISTRATION_CLOSED = "registration_closed"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ScheduleStatus(str, enum.Enum):
    PROPOSED = "proposed"
    CONFIRMED = "confirmed"
    MODIFIED = "modified"
    CANCELLED = "cancelled"


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    location = Column(String(200))
    status = Column(Enum(EventStatus), default=EventStatus.DRAFT)
    max_participants = Column(Integer)
    qualification_rules = Column(Text)
    advancement_rules = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    categories = relationship("EventCategory", back_populates="event")
    registrations = relationship("Registration", back_populates="event")
    schedules = relationship("Schedule", back_populates="event")
    results = relationship("Result", back_populates="event")


class EventCategory(Base):
    __tablename__ = "event_categories"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    name = Column(String(100), nullable=False)
    sport_type = Column(String(100), nullable=False)
    gender = Column(String(20))
    age_group = Column(String(50))
    min_qualification_result = Column(Float)
    result_unit = Column(String(20))
    estimated_duration = Column(Integer, nullable=False)
    max_participants = Column(Integer)
    rounds = Column(Integer, default=1)

    event = relationship("Event", back_populates="categories")


class Venue(Base):
    __tablename__ = "venues"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    location = Column(String(200))
    capacity = Column(Integer)
    sport_types = Column(String(500))
    has_timing_system = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    schedules = relationship("Schedule", back_populates="venue")
    resources = relationship("VenueResource", back_populates="venue")
    bookings = relationship("ResourceBooking", back_populates="venue")


class Schedule(Base):
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("event_categories.id"), nullable=False)
    venue_id = Column(Integer, ForeignKey("venues.id"), nullable=False)
    round_number = Column(Integer, default=1)
    group_name = Column(String(50))
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(Enum(ScheduleStatus), default=ScheduleStatus.PROPOSED)
    has_conflicts = Column(Boolean, default=False)
    conflict_notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    event = relationship("Event", back_populates="schedules")
    category = relationship("EventCategory")
    venue = relationship("Venue", back_populates="schedules")
    results = relationship("Result", back_populates="schedule")
