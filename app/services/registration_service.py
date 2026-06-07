from sqlalchemy.orm import Session
from typing import List, Tuple, Optional
import json
from datetime import datetime

from app.models.athlete import Athlete, AthleteHistory, Registration, RegistrationStatus, SeedGroup
from app.models.event import Event, EventCategory


class RegistrationService:
    def __init__(self, db: Session):
        self.db = db

    def check_qualification(
        self, athlete_id: int, category_id: int
    ) -> Tuple[bool, str, float]:
        athlete = self.db.query(Athlete).filter(Athlete.id == athlete_id).first()
        category = self.db.query(EventCategory).filter(EventCategory.id == category_id).first()

        if not athlete or not category:
            return False, "运动员或项目不存在", 0.0

        if category.min_qualification_result is None:
            return True, "无资格线要求", 0.0

        histories = self.db.query(AthleteHistory).filter(
            AthleteHistory.athlete_id == athlete_id,
            AthleteHistory.category == category.sport_type
        ).order_by(AthleteHistory.result).all()

        if not histories:
            return False, "无历史成绩记录", 0.0

        best_result = histories[0].result
        seed_score = self._calculate_seed_score(histories, category.sport_type)

        if best_result <= category.min_qualification_result:
            return True, f"成绩达标，最佳成绩: {best_result} {category.result_unit}", seed_score
        else:
            return False, f"成绩未达标，最佳成绩: {best_result} {category.result_unit}，资格线: {category.min_qualification_result}", seed_score

    def _calculate_seed_score(self, histories: List[AthleteHistory], sport_type: str) -> float:
        if not histories:
            return 0.0

        recent_histories = [h for h in histories if (datetime.now() - h.event_date).days <= 365]
        if not recent_histories:
            recent_histories = histories[:5]

        results = [h.result for h in recent_histories[:5]]
        avg_result = sum(results) / len(results)

        pb = min(h.result for h in histories)
        rank_score = sum(1 / h.rank for h in recent_histories if h.rank and h.rank > 0)

        seed_score = (1 / avg_result) * 1000 + rank_score * 50 + (1 / pb) * 500
        return round(seed_score, 2)

    def _determine_seed_group(self, seed_score: float, all_scores: List[float]) -> SeedGroup:
        if not all_scores:
            return SeedGroup.NOT_SEEDED

        sorted_scores = sorted(all_scores, reverse=True)
        n = len(sorted_scores)

        if n <= 4:
            percentile = (sorted_scores.index(seed_score) + 1) / n
        else:
            percentile = (sorted_scores.index(seed_score) + 1) / n if seed_score in sorted_scores else 0.5

        if percentile <= 0.25:
            return SeedGroup.GROUP_1
        elif percentile <= 0.5:
            return SeedGroup.GROUP_2
        elif percentile <= 0.75:
            return SeedGroup.GROUP_3
        else:
            return SeedGroup.GROUP_4

    def check_consistency(self, athlete_id: int, event_id: int) -> Tuple[bool, List[str]]:
        athlete = self.db.query(Athlete).filter(Athlete.id == athlete_id).first()
        if not athlete:
            return False, ["运动员不存在"]

        issues = []

        if not athlete.id_card or len(athlete.id_card) < 10:
            issues.append("身份证件信息不完整")

        if not athlete.birth_date:
            issues.append("出生日期缺失")

        if not athlete.team:
            issues.append("所属团队缺失")

        existing_regs = self.db.query(Registration).filter(
            Registration.athlete_id == athlete_id,
            Registration.event_id == event_id,
            Registration.status.in_([RegistrationStatus.APPROVED, RegistrationStatus.PENDING])
        ).all()

        if existing_regs:
            issues.append("已在该赛事中报名")

        return len(issues) == 0, issues

    def create_registration(
        self, athlete_id: int, event_id: int, category_id: int
    ) -> Registration:
        qualification_passed, qualification_notes, seed_score = self.check_qualification(
            athlete_id, category_id
        )
        consistency_passed, consistency_issues = self.check_consistency(athlete_id, event_id)

        all_registrations = self.db.query(Registration).filter(
            Registration.event_id == event_id,
            Registration.category_id == category_id
        ).all()
        all_scores = [r.seed_score for r in all_registrations if r.seed_score]
        all_scores.append(seed_score)
        seed_group = self._determine_seed_group(seed_score, all_scores)

        status = RegistrationStatus.PENDING
        if not qualification_passed:
            status = RegistrationStatus.REJECTED
        elif not consistency_passed:
            status = RegistrationStatus.NEEDS_REVIEW

        registration = Registration(
            athlete_id=athlete_id,
            event_id=event_id,
            category_id=category_id,
            status=status,
            seed_group=seed_group,
            seed_score=seed_score,
            qualification_passed=qualification_passed,
            qualification_notes=qualification_notes,
            consistency_check_passed=consistency_passed,
            consistency_issues=json.dumps(consistency_issues, ensure_ascii=False) if consistency_issues else None
        )

        self.db.add(registration)
        self.db.commit()
        self.db.refresh(registration)
        return registration

    def review_registration(
        self, registration_id: int, reviewer_id: int,
        approved: bool, notes: Optional[str] = None
    ) -> Registration:
        registration = self.db.query(Registration).filter(
            Registration.id == registration_id
        ).first()

        if not registration:
            raise ValueError("报名记录不存在")

        registration.status = RegistrationStatus.APPROVED if approved else RegistrationStatus.REJECTED
        registration.reviewed_by = reviewer_id
        registration.reviewed_at = datetime.utcnow()
        registration.review_notes = notes

        self.db.commit()
        self.db.refresh(registration)
        return registration

    def get_event_registrations(
        self, event_id: int, status: Optional[RegistrationStatus] = None
    ) -> List[Registration]:
        query = self.db.query(Registration).filter(Registration.event_id == event_id)
        if status:
            query = query.filter(Registration.status == status)
        return query.order_by(Registration.seed_score.desc()).all()

    def get_athlete_registrations(self, athlete_id: int) -> List[Registration]:
        return self.db.query(Registration).filter(
            Registration.athlete_id == athlete_id
        ).order_by(Registration.submitted_at.desc()).all()
