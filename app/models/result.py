from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Enum, Float, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class ResultStatus(str, enum.Enum):
    PRELIMINARY = "preliminary"
    OFFICIAL = "official"
    PROTESTED = "protested"
    DISQUALIFIED = "disqualified"


class FoulType(str, enum.Enum):
    FALSE_START = "false_start"
    LANE_VIOLATION = "lane_violation"
    TIMING_ERROR = "timing_error"
    EQUIPMENT_FAULT = "equipment_fault"
    UNSPORTING_BEHAVIOR = "unsporting_behavior"
    OTHER = "other"


class AdvancementType(str, enum.Enum):
    BY_RANK = "by_rank"
    BY_TIME = "by_time"
    BY_POSITION = "by_position"
    WILDCARD = "wildcard"


class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    schedule_id = Column(Integer, ForeignKey("schedules.id"), nullable=False)
    athlete_id = Column(Integer, ForeignKey("athletes.id"), nullable=False)
    registration_id = Column(Integer, ForeignKey("registrations.id"))
    result_value = Column(Float, nullable=False)
    result_unit = Column(String(20), nullable=False)
    rank = Column(Integer)
    position = Column(Integer)
    status = Column(Enum(ResultStatus), default=ResultStatus.PRELIMINARY)
    is_pb = Column(Boolean, default=False)
    is_sb = Column(Boolean, default=False)
    notes = Column(Text)
    recorded_by = Column(Integer, ForeignKey("users.id"))
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    locked = Column(Boolean, default=False)
    locked_at = Column(DateTime(timezone=True))
    locked_by = Column(Integer, ForeignKey("users.id"))

    event = relationship("Event", back_populates="results")
    schedule = relationship("Schedule", back_populates="results")
    athlete = relationship("Athlete")
    registration = relationship("Registration")
    fouls = relationship("FoulRecord", back_populates="result")
    advancements = relationship("Advancement", back_populates="result")


class FoulRecord(Base):
    __tablename__ = "foul_records"

    id = Column(Integer, primary_key=True, index=True)
    result_id = Column(Integer, ForeignKey("results.id"), nullable=False)
    foul_type = Column(Enum(FoulType), nullable=False)
    description = Column(Text)
    auto_detected = Column(Boolean, default=False)
    detected_by = Column(Integer, ForeignKey("users.id"))
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
    appealed = Column(Boolean, default=False)
    appeal_result = Column(String(50))
    appeal_notes = Column(Text)

    result = relationship("Result", back_populates="fouls")


class Advancement(Base):
    __tablename__ = "advancements"

    id = Column(Integer, primary_key=True, index=True)
    result_id = Column(Integer, ForeignKey("results.id"), nullable=False)
    from_round = Column(Integer, nullable=False)
    to_round = Column(Integer, nullable=False)
    to_category_id = Column(Integer, ForeignKey("event_categories.id"))
    advancement_type = Column(Enum(AdvancementType), nullable=False)
    qualifier_value = Column(Float)
    advanced = Column(Boolean, default=False)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    generated_by = Column(Integer, ForeignKey("users.id"))

    result = relationship("Result", back_populates="advancements")
    to_category = relationship("EventCategory")
