from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Enum, Float, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"


class RegistrationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVIEW = "needs_review"


class SeedGroup(str, enum.Enum):
    GROUP_1 = "group_1"
    GROUP_2 = "group_2"
    GROUP_3 = "group_3"
    GROUP_4 = "group_4"
    NOT_SEEDED = "not_seeded"


class Athlete(Base):
    __tablename__ = "athletes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    name = Column(String(100), nullable=False)
    gender = Column(Enum(Gender), nullable=False)
    birth_date = Column(DateTime, nullable=False)
    nationality = Column(String(50), nullable=False)
    id_card = Column(String(50), unique=True, nullable=False)
    team = Column(String(100))
    coach_id = Column(Integer, ForeignKey("users.id"))
    height = Column(Float)
    weight = Column(Float)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User", foreign_keys=[user_id])
    coach = relationship("User", foreign_keys=[coach_id])
    histories = relationship("AthleteHistory", back_populates="athlete")
    registrations = relationship("Registration", back_populates="athlete")


class AthleteHistory(Base):
    __tablename__ = "athlete_histories"

    id = Column(Integer, primary_key=True, index=True)
    athlete_id = Column(Integer, ForeignKey("athletes.id"), nullable=False)
    event_name = Column(String(200), nullable=False)
    event_date = Column(DateTime, nullable=False)
    category = Column(String(100), nullable=False)
    result = Column(Float, nullable=False)
    result_unit = Column(String(20), nullable=False)
    rank = Column(Integer)
    is_pb = Column(Boolean, default=False)
    is_sb = Column(Boolean, default=False)
    location = Column(String(200))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    athlete = relationship("Athlete", back_populates="histories")


class Registration(Base):
    __tablename__ = "registrations"

    id = Column(Integer, primary_key=True, index=True)
    athlete_id = Column(Integer, ForeignKey("athletes.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("event_categories.id"), nullable=False)
    status = Column(Enum(RegistrationStatus), default=RegistrationStatus.PENDING)
    seed_group = Column(Enum(SeedGroup), default=SeedGroup.NOT_SEEDED)
    seed_score = Column(Float)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    reviewed_at = Column(DateTime(timezone=True))
    review_notes = Column(Text)
    consistency_check_passed = Column(Boolean)
    consistency_issues = Column(Text)
    qualification_passed = Column(Boolean)
    qualification_notes = Column(Text)

    athlete = relationship("Athlete", back_populates="registrations")
    event = relationship("Event", back_populates="registrations")
    category = relationship("EventCategory")
    reviewer = relationship("User", foreign_keys=[reviewed_by])
