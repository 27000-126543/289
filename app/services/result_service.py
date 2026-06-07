from sqlalchemy.orm import Session
from typing import List, Dict, Optional, Tuple
from datetime import datetime

from app.models.result import Result, ResultStatus, FoulRecord, FoulType, Advancement, AdvancementType
from app.models.athlete import Athlete, AthleteHistory
from app.models.event import EventCategory, Schedule


class ResultService:
    def __init__(self, db: Session):
        self.db = db

    def detect_fouls(self, result_value: float, category_id: int, athlete_id: int) -> List[FoulType]:
        category = self.db.query(EventCategory).filter(EventCategory.id == category_id).first()
        if not category:
            return []

        fouls = []

        if result_value <= 0:
            fouls.append(FoulType.TIMING_ERROR)

        if category.sport_type in ["田径短跑", "游泳"]:
            if result_value < 0.1:
                fouls.append(FoulType.FALSE_START)

        athlete = self.db.query(Athlete).filter(Athlete.id == athlete_id).first()
        if athlete:
            histories = self.db.query(AthleteHistory).filter(
                AthleteHistory.athlete_id == athlete_id,
                AthleteHistory.category == category.sport_type
            ).all()
            if histories:
                best_result = min(h.result for h in histories)
                if result_value < best_result * 0.5:
                    fouls.append(FoulType.TIMING_ERROR)

        return fouls

    def check_pb_sb(self, athlete_id: int, category: str, result_value: float) -> Tuple[bool, bool]:
        histories = self.db.query(AthleteHistory).filter(
            AthleteHistory.athlete_id == athlete_id,
            AthleteHistory.category == category
        ).all()

        if not histories:
            return True, True

        current_year = datetime.now().year
        sb_histories = [h for h in histories if h.event_date.year == current_year]

        is_pb = all(result_value < h.result for h in histories)
        is_sb = all(result_value < h.result for h in sb_histories) if sb_histories else True

        return is_pb, is_sb

    def create_result(
        self, event_id: int, schedule_id: int, athlete_id: int,
        result_value: float, result_unit: str, position: int,
        recorded_by: int, registration_id: Optional[int] = None
    ) -> Result:
        schedule = self.db.query(Schedule).filter(Schedule.id == schedule_id).first()
        if not schedule:
            raise ValueError("赛程不存在")

        category = schedule.category
        if not category:
            raise ValueError("项目类别不存在")

        auto_fouls = self.detect_fouls(result_value, category.id, athlete_id)
        is_pb, is_sb = self.check_pb_sb(athlete_id, category.sport_type, result_value)

        result = Result(
            event_id=event_id,
            schedule_id=schedule_id,
            athlete_id=athlete_id,
            registration_id=registration_id,
            result_value=result_value,
            result_unit=result_unit,
            position=position,
            status=ResultStatus.PRELIMINARY,
            is_pb=is_pb,
            is_sb=is_sb,
            recorded_by=recorded_by
        )

        self.db.add(result)
        self.db.flush()

        for foul_type in auto_fouls:
            foul = FoulRecord(
                result_id=result.id,
                foul_type=foul_type,
                description=f"自动检测到: {foul_type.value}",
                auto_detected=True
            )
            self.db.add(foul)

        self.db.commit()
        self.db.refresh(result)

        self._update_rankings(schedule_id)

        return result

    def add_foul(
        self, result_id: int, foul_type: FoulType, description: str,
        detected_by: int, auto_detected: bool = False
    ) -> FoulRecord:
        result = self.db.query(Result).filter(Result.id == result_id).first()
        if not result:
            raise ValueError("成绩记录不存在")

        foul = FoulRecord(
            result_id=result_id,
            foul_type=foul_type,
            description=description,
            auto_detected=auto_detected,
            detected_by=detected_by
        )

        self.db.add(foul)
        self.db.commit()
        self.db.refresh(foul)

        if foul_type in [FoulType.FALSE_START, FoulType.LANE_VIOLATION, FoulType.UNSPORTING_BEHAVIOR]:
            result.status = ResultStatus.DISQUALIFIED
            self.db.commit()

        return foul

    def _update_rankings(self, schedule_id: int) -> None:
        results = self.db.query(Result).filter(
            Result.schedule_id == schedule_id,
            Result.status.notin_([ResultStatus.DISQUALIFIED])
        ).order_by(Result.result_value).all()

        for rank, result in enumerate(results, 1):
            result.rank = rank

        self.db.commit()

    def finalize_results(self, schedule_id: int) -> List[Result]:
        results = self.db.query(Result).filter(Result.schedule_id == schedule_id).all()

        for result in results:
            if result.status != ResultStatus.DISQUALIFIED:
                result.status = ResultStatus.OFFICIAL

        self._update_rankings(schedule_id)
        self.db.commit()

        return results

    def generate_advancements(
        self, from_schedule_id: int, to_category_id: int,
        advancement_type: AdvancementType, qualifier_count: int = 8,
        qualifier_value: Optional[float] = None
    ) -> List[Advancement]:
        from_schedule = self.db.query(Schedule).filter(Schedule.id == from_schedule_id).first()
        if not from_schedule:
            raise ValueError("源赛程不存在")

        to_category = self.db.query(EventCategory).filter(EventCategory.id == to_category_id).first()
        if not to_category:
            raise ValueError("目标项目不存在")

        results = self.db.query(Result).filter(
            Result.schedule_id == from_schedule_id,
            Result.status == ResultStatus.OFFICIAL
        ).order_by(Result.result_value).all()

        advancements = []

        if advancement_type == AdvancementType.BY_RANK:
            qualified = results[:qualifier_count]
        elif advancement_type == AdvancementType.BY_TIME and qualifier_value:
            qualified = [r for r in results if r.result_value <= qualifier_value]
        else:
            qualified = results[:qualifier_count]

        for result in qualified:
            advancement = Advancement(
                result_id=result.id,
                from_round=from_schedule.round_number,
                to_round=from_schedule.round_number + 1,
                to_category_id=to_category_id,
                advancement_type=advancement_type,
                qualifier_value=result.result_value,
                advanced=True
            )
            self.db.add(advancement)
            advancements.append(advancement)

        self.db.commit()
        return advancements

    def get_schedule_results(self, schedule_id: int) -> List[Result]:
        return self.db.query(Result).filter(
            Result.schedule_id == schedule_id
        ).order_by(Result.rank).all()

    def get_athlete_results(self, athlete_id: int, event_id: Optional[int] = None) -> List[Result]:
        query = self.db.query(Result).filter(Result.athlete_id == athlete_id)
        if event_id:
            query = query.filter(Result.event_id == event_id)
        return query.order_by(Result.recorded_at.desc()).all()

    def get_event_results(self, event_id: int) -> List[Result]:
        return self.db.query(Result).filter(Result.event_id == event_id).order_by(Result.recorded_at).all()

    def get_advancement_list(self, schedule_id: int) -> Dict:
        advancements = self.db.query(Advancement).join(Result).filter(
            Result.schedule_id == schedule_id,
            Advancement.advanced == True
        ).all()

        return {
            "schedule_id": schedule_id,
            "total_advanced": len(advancements),
            "advancements": [
                {
                    "athlete_id": a.result.athlete_id,
                    "athlete_name": a.result.athlete.name if a.result.athlete else None,
                    "result": a.result.result_value,
                    "rank": a.result.rank,
                    "advancement_type": a.advancement_type.value,
                    "to_round": a.to_round
                }
                for a in advancements
            ]
        }

    def lock_results(self, schedule_id: int, locked_by: int) -> None:
        results = self.db.query(Result).filter(Result.schedule_id == schedule_id).all()
        for result in results:
            result.locked = True
            result.locked_at = datetime.utcnow()
            result.locked_by = locked_by
        self.db.commit()

    def update_result(
        self, result_id: int, result_value: Optional[float] = None,
        status: Optional[ResultStatus] = None, notes: Optional[str] = None
    ) -> Result:
        result = self.db.query(Result).filter(Result.id == result_id).first()
        if not result:
            raise ValueError("成绩记录不存在")

        if result.locked:
            raise ValueError("成绩已锁定，无法修改")

        if result_value is not None:
            result.result_value = result_value
        if status is not None:
            result.status = status
        if notes is not None:
            result.notes = notes

        self.db.commit()
        self.db.refresh(result)

        self._update_rankings(result.schedule_id)

        return result
