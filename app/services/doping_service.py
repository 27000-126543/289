from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Tuple
from datetime import datetime, timedelta
import random
import uuid
import json

from app.models.doping import (
    DopingTest, DopingTestStatus, DopingTestType,
    DopingApproval, ApprovalStatus, ApprovalLevel,
    Suspension, SuspensionStatus
)
from app.models.athlete import Athlete, Registration, RegistrationStatus
from app.models.event import Event, Schedule
from app.models.result import Result, ResultStatus
from app.models.user import User, UserRole
from app.config import settings


class DopingService:
    def __init__(self, db: Session):
        self.db = db

    def generate_random_tests(
        self, event_id: int, test_type: DopingTestType = DopingTestType.RANDOM,
        ratio: Optional[float] = None
    ) -> List[DopingTest]:
        if ratio is None:
            ratio = settings.DOPING_TEST_RATIO

        registrations = self.db.query(Registration).filter(
            Registration.event_id == event_id,
            Registration.status == RegistrationStatus.APPROVED
        ).all()

        if not registrations:
            return []

        athlete_ids = [r.athlete_id for r in registrations]
        sample_size = max(1, int(len(athlete_ids) * ratio))
        selected_ids = random.sample(athlete_ids, min(sample_size, len(athlete_ids)))

        tests = []
        for athlete_id in selected_ids:
            test = DopingTest(
                athlete_id=athlete_id,
                event_id=event_id,
                test_type=test_type,
                status=DopingTestStatus.PENDING,
                sample_id=str(uuid.uuid4())[:8].upper()
            )
            self.db.add(test)
            tests.append(test)

        self.db.commit()
        for test in tests:
            self.db.refresh(test)

        return tests

    def generate_targeted_test(
        self, athlete_id: int, event_id: Optional[int] = None,
        schedule_id: Optional[int] = None
    ) -> DopingTest:
        test = DopingTest(
            athlete_id=athlete_id,
            event_id=event_id,
            schedule_id=schedule_id,
            test_type=DopingTestType.TARGETED,
            status=DopingTestStatus.PENDING,
            sample_id=str(uuid.uuid4())[:8].upper()
        )
        self.db.add(test)
        self.db.commit()
        self.db.refresh(test)
        return test

    def collect_sample(
        self, test_id: int, collected_by: int
    ) -> DopingTest:
        test = self.db.query(DopingTest).filter(DopingTest.id == test_id).first()
        if not test:
            raise ValueError("检测记录不存在")

        test.status = DopingTestStatus.SAMPLE_COLLECTED
        test.collected_at = datetime.utcnow()
        test.collected_by = collected_by

        self.db.commit()
        self.db.refresh(test)
        return test

    def submit_lab_result(
        self, test_id: int, test_result: str, substances_found: Optional[str] = None,
        lab_report_url: Optional[str] = None
    ) -> DopingTest:
        test = self.db.query(DopingTest).filter(DopingTest.id == test_id).first()
        if not test:
            raise ValueError("检测记录不存在")

        test.status = DopingTestStatus.POSITIVE if test_result.lower() == "positive" else DopingTestStatus.NEGATIVE
        test.test_result = test_result
        test.substances_found = substances_found
        test.lab_report_url = lab_report_url
        test.result_received_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(test)

        if test.status == DopingTestStatus.POSITIVE:
            self._initiate_approval_flow(test)

        return test

    def _initiate_approval_flow(self, test: DopingTest) -> None:
        athlete = self.db.query(Athlete).filter(Athlete.id == test.athlete_id).first()
        if not athlete:
            return

        coach_approval = DopingApproval(
            doping_test_id=test.id,
            level=ApprovalLevel.COACH,
            status=ApprovalStatus.PENDING,
            assigned_to=athlete.coach_id,
            deadline_at=datetime.utcnow() + timedelta(hours=settings.APPROVAL_TIMEOUT_HOURS)
        )
        self.db.add(coach_approval)
        self.db.commit()

    def process_approval(
        self, approval_id: int, decided_by: int,
        approved: bool, decision_notes: Optional[str] = None
    ) -> DopingApproval:
        approval = self.db.query(DopingApproval).filter(DopingApproval.id == approval_id).first()
        if not approval:
            raise ValueError("审批记录不存在")

        approval.status = ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED
        approval.decided_by = decided_by
        approval.decided_at = datetime.utcnow()
        approval.decision_notes = decision_notes

        self.db.commit()
        self.db.refresh(approval)

        if approved and approval.level == ApprovalLevel.COACH:
            self._escalate_to_committee(approval.doping_test_id)
        elif approved and approval.level == ApprovalLevel.DISCIPLINE_COMMITTEE:
            self._execute_suspension(approval.doping_test_id)

        return approval

    def _escalate_to_committee(self, test_id: int) -> None:
        committee_members = self.db.query(User).filter(
            User.role == UserRole.DISCIPLINE_COMMITTEE,
            User.is_active == True
        ).all()

        if committee_members:
            committee_approval = DopingApproval(
                doping_test_id=test_id,
                level=ApprovalLevel.DISCIPLINE_COMMITTEE,
                status=ApprovalStatus.PENDING,
                assigned_to=committee_members[0].id,
                deadline_at=datetime.utcnow() + timedelta(hours=settings.APPROVAL_TIMEOUT_HOURS)
            )
            self.db.add(committee_approval)
            self.db.commit()

    def _execute_suspension(self, test_id: int) -> None:
        test = self.db.query(DopingTest).filter(DopingTest.id == test_id).first()
        if not test:
            return

        suspension = Suspension(
            doping_test_id=test_id,
            athlete_id=test.athlete_id,
            status=SuspensionStatus.ACTIVE,
            start_date=datetime.utcnow(),
            duration_days=365 * 2,
            end_date=datetime.utcnow() + timedelta(days=365 * 2),
            reason=f"兴奋剂检测阳性: {test.substances_found or '未知物质'}",
            medals_revoked=True,
            results_voided=True
        )
        self.db.add(suspension)

        if test.event_id:
            results = self.db.query(Result).filter(
                Result.athlete_id == test.athlete_id,
                Result.event_id == test.event_id,
                Result.locked == False
            ).all()
            for result in results:
                result.status = ResultStatus.DISQUALIFIED

        self.db.commit()

    def check_timeout_approvals(self) -> Tuple[List[DopingApproval], Dict]:
        now = datetime.utcnow()
        timed_out_approvals = self.db.query(DopingApproval).filter(
            DopingApproval.status == ApprovalStatus.PENDING,
            DopingApproval.deadline_at <= now
        ).all()

        summary = {
            "total_timed_out": len(timed_out_approvals),
            "escalated_to_committee": 0,
            "auto_suspended": 0,
            "details": []
        }

        for approval in timed_out_approvals:
            approval.status = ApprovalStatus.TIMED_OUT
            approval.escalated = True
            approval.escalated_at = now
            
            detail = {
                "approval_id": approval.id,
                "level": approval.level.value,
                "previous_deadline": approval.deadline_at.isoformat()
            }

            if approval.level == ApprovalLevel.COACH:
                self._escalate_to_committee(approval.doping_test_id)
                summary["escalated_to_committee"] += 1
                detail["action"] = "escalated_to_committee"
                detail["message"] = "教练审批超时，自动升级到纪律委员会"
            elif approval.level == ApprovalLevel.DISCIPLINE_COMMITTEE:
                self._execute_suspension(approval.doping_test_id)
                summary["auto_suspended"] += 1
                detail["action"] = "auto_suspended"
                detail["message"] = "纪律委员会审批超时，自动执行禁赛"
            
            summary["details"].append(detail)

        self.db.commit()
        return timed_out_approvals, summary

    def send_reminders(self) -> Tuple[List[DopingApproval], Dict]:
        now = datetime.utcnow()
        reminder_threshold_30min = now + timedelta(minutes=30)
        reminder_threshold_1hour = now + timedelta(hours=1)
        reminder_threshold_2hour = now + timedelta(hours=2)
        
        summary = {
            "total_reminders_sent": 0,
            "reminders_30min": 0,
            "reminders_1hour": 0,
            "reminders_2hour": 0,
            "already_overdue": 0,
            "details": []
        }

        pending_approvals = self.db.query(DopingApproval).filter(
            DopingApproval.status == ApprovalStatus.PENDING
        ).all()

        reminders_sent = []
        for approval in pending_approvals:
            time_remaining = approval.deadline_at - now
            total_seconds = time_remaining.total_seconds()
            
            detail = {
                "approval_id": approval.id,
                "level": approval.level.value,
                "deadline": approval.deadline_at.isoformat(),
                "time_remaining_minutes": int(total_seconds / 60)
            }

            if total_seconds <= 0:
                summary["already_overdue"] += 1
                detail["reminder_type"] = "overdue"
                detail["message"] = "审批已超时，请立即处理或等待自动升级"
                self._add_reminder_history(approval, "overdue")
                reminders_sent.append(approval)
            elif total_seconds <= 1800 and not approval.reminder_sent:
                approval.reminder_sent = True
                summary["reminders_30min"] += 1
                detail["reminder_type"] = "30min_warning"
                detail["message"] = "审批即将在30分钟内超时，请尽快处理"
                self._add_reminder_history(approval, "30min_warning")
                reminders_sent.append(approval)
            elif total_seconds <= 3600:
                second_reminder_key = "reminder_1hour_sent"
                if not self._check_reminder_flag(approval, second_reminder_key):
                    self._set_reminder_flag(approval, second_reminder_key)
                    summary["reminders_1hour"] += 1
                    detail["reminder_type"] = "1hour_warning"
                    detail["message"] = "审批将在1小时内超时，请及时处理"
                    self._add_reminder_history(approval, "1hour_warning")
                    reminders_sent.append(approval)
            elif total_seconds <= 7200:
                first_reminder_key = "reminder_2hour_sent"
                if not self._check_reminder_flag(approval, first_reminder_key):
                    self._set_reminder_flag(approval, first_reminder_key)
                    summary["reminders_2hour"] += 1
                    detail["reminder_type"] = "2hour_warning"
                    detail["message"] = "审批将在2小时内超时，请安排处理"
                    self._add_reminder_history(approval, "2hour_warning")
                    reminders_sent.append(approval)
            
            if "reminder_type" in detail:
                summary["details"].append(detail)

        summary["total_reminders_sent"] = len(reminders_sent)
        self.db.commit()
        return reminders_sent, summary

    def _add_reminder_history(self, approval: DopingApproval, reminder_type: str) -> None:
        history = getattr(approval, 'reminder_history', None)
        if history is None:
            history = []
        try:
            history_list = json.loads(history) if isinstance(history, str) else []
        except (json.JSONDecodeError, TypeError):
            history_list = []
        
        history_list.append({
            "type": reminder_type,
            "sent_at": datetime.utcnow().isoformat()
        })
        
        setattr(approval, 'reminder_history', json.dumps(history_list, ensure_ascii=False))

    def _check_reminder_flag(self, approval: DopingApproval, flag_key: str) -> bool:
        flags = getattr(approval, 'reminder_flags', None)
        if flags is None:
            return False
        try:
            flags_dict = json.loads(flags) if isinstance(flags, str) else {}
            return flags_dict.get(flag_key, False)
        except (json.JSONDecodeError, TypeError):
            return False

    def _set_reminder_flag(self, approval: DopingApproval, flag_key: str) -> None:
        flags = getattr(approval, 'reminder_flags', None)
        try:
            flags_dict = json.loads(flags) if isinstance(flags, str) else {}
        except (json.JSONDecodeError, TypeError):
            flags_dict = {}
        
        flags_dict[flag_key] = True
        setattr(approval, 'reminder_flags', json.dumps(flags_dict))

    def get_approval_timeline(self, approval_id: int) -> Dict:
        approval = self.db.query(DopingApproval).filter(DopingApproval.id == approval_id).first()
        if not approval:
            raise ValueError("审批记录不存在")
        
        timeline = []
        timeline.append({
            "event": "审批创建",
            "time": approval.assigned_at.isoformat() if approval.assigned_at else None,
            "level": approval.level.value,
            "description": f"审批任务创建，截止时间: {approval.deadline_at.isoformat() if approval.deadline_at else '未知'}"
        })
        
        if approval.reminder_sent:
            timeline.append({
                "event": "催办提醒发送",
                "time": "30分钟前",
                "level": approval.level.value,
                "description": "已发送30分钟超时预警提醒"
            })
        
        if approval.escalated:
            timeline.append({
                "event": "审批升级",
                "time": approval.escalated_at.isoformat() if approval.escalated_at else None,
                "level": approval.level.value,
                "description": "审批超时，自动升级到下一级"
            })
        
        if approval.decided_at:
            timeline.append({
                "event": "审批完成",
                "time": approval.decided_at.isoformat(),
                "level": approval.level.value,
                "description": f"审批已{'通过' if approval.status == ApprovalStatus.APPROVED else '拒绝'}"
            })
        
        return {
            "approval_id": approval.id,
            "current_status": approval.status.value,
            "current_level": approval.level.value,
            "is_overdue": approval.deadline_at < datetime.utcnow() if approval.deadline_at else False,
            "deadline": approval.deadline_at.isoformat() if approval.deadline_at else None,
            "timeline": timeline
        }

    def get_athlete_tests(self, athlete_id: int) -> List[DopingTest]:
        return self.db.query(DopingTest).filter(
            DopingTest.athlete_id == athlete_id
        ).order_by(DopingTest.created_at.desc()).all()

    def get_event_tests(self, event_id: int, status: Optional[DopingTestStatus] = None) -> List[DopingTest]:
        query = self.db.query(DopingTest).filter(DopingTest.event_id == event_id)
        if status:
            query = query.filter(DopingTest.status == status)
        return query.order_by(DopingTest.created_at.desc()).all()

    def get_pending_approvals(self, user_id: int) -> List[DopingApproval]:
        return self.db.query(DopingApproval).filter(
            DopingApproval.assigned_to == user_id,
            DopingApproval.status == ApprovalStatus.PENDING
        ).order_by(DopingApproval.deadline_at).all()

    def get_active_suspensions(self) -> List[Suspension]:
        return self.db.query(Suspension).filter(
            Suspension.status == SuspensionStatus.ACTIVE,
            Suspension.end_date > datetime.utcnow()
        ).all()

    def is_athlete_suspended(self, athlete_id: int) -> bool:
        active_suspension = self.db.query(Suspension).filter(
            Suspension.athlete_id == athlete_id,
            Suspension.status == SuspensionStatus.ACTIVE,
            Suspension.start_date <= datetime.utcnow(),
            Suspension.end_date > datetime.utcnow()
        ).first()
        return active_suspension is not None
