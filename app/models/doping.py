from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Enum, Float, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class DopingTestStatus(str, enum.Enum):
    PENDING = "pending"
    SAMPLE_COLLECTED = "sample_collected"
    IN_LAB = "in_lab"
    NEGATIVE = "negative"
    POSITIVE = "positive"
    INVALID = "invalid"


class DopingTestType(str, enum.Enum):
    RANDOM = "random"
    TARGETED = "targeted"
    POST_COMPETITION = "post_competition"
    OUT_OF_COMPETITION = "out_of_competition"


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    TIMED_OUT = "timed_out"


class ApprovalLevel(str, enum.Enum):
    COACH = "coach"
    DISCIPLINE_COMMITTEE = "discipline_committee"


class SuspensionStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    APPEALED = "appealed"
    OVERTURNED = "overturned"


class DopingTest(Base):
    __tablename__ = "doping_tests"

    id = Column(Integer, primary_key=True, index=True)
    athlete_id = Column(Integer, ForeignKey("athletes.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"))
    schedule_id = Column(Integer, ForeignKey("schedules.id"))
    test_type = Column(Enum(DopingTestType), nullable=False)
    status = Column(Enum(DopingTestStatus), default=DopingTestStatus.PENDING)
    sample_id = Column(String(100), unique=True)
    collected_at = Column(DateTime(timezone=True))
    collected_by = Column(Integer, ForeignKey("users.id"))
    lab_received_at = Column(DateTime(timezone=True))
    result_received_at = Column(DateTime(timezone=True))
    test_result = Column(String(50))
    substances_found = Column(Text)
    lab_report_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    athlete = relationship("Athlete")
    event = relationship("Event")
    schedule = relationship("Schedule")
    approvals = relationship("DopingApproval", back_populates="doping_test")
    suspension = relationship("Suspension", back_populates="doping_test", uselist=False)


class DopingApproval(Base):
    __tablename__ = "doping_approvals"

    id = Column(Integer, primary_key=True, index=True)
    doping_test_id = Column(Integer, ForeignKey("doping_tests.id"), nullable=False)
    level = Column(Enum(ApprovalLevel), nullable=False)
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING)
    assigned_to = Column(Integer, ForeignKey("users.id"))
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())
    decided_at = Column(DateTime(timezone=True))
    decided_by = Column(Integer, ForeignKey("users.id"))
    decision_notes = Column(Text)
    deadline_at = Column(DateTime(timezone=True))
    reminder_sent = Column(Boolean, default=False)
    escalated = Column(Boolean, default=False)
    escalated_at = Column(DateTime(timezone=True))

    doping_test = relationship("DopingTest", back_populates="approvals")
    assignee = relationship("User", foreign_keys=[assigned_to])
    decider = relationship("User", foreign_keys=[decided_by])


class Suspension(Base):
    __tablename__ = "suspensions"

    id = Column(Integer, primary_key=True, index=True)
    doping_test_id = Column(Integer, ForeignKey("doping_tests.id"), nullable=False)
    athlete_id = Column(Integer, ForeignKey("athletes.id"), nullable=False)
    status = Column(Enum(SuspensionStatus), default=SuspensionStatus.ACTIVE)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True))
    duration_days = Column(Integer)
    reason = Column(Text)
    medals_revoked = Column(Boolean, default=False)
    results_voided = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    doping_test = relationship("DopingTest", back_populates="suspension")
    athlete = relationship("Athlete")
