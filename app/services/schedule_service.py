from sqlalchemy.orm import Session
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
import json

from app.models.event import Event, EventCategory, Venue, Schedule, ScheduleStatus
from app.models.athlete import Registration, RegistrationStatus


class ScheduleService:
    def __init__(self, db: Session):
        self.db = db

    def check_venue_availability(
        self, venue_id: int, start_time: datetime, end_time: datetime,
        exclude_schedule_id: Optional[int] = None
    ) -> bool:
        query = self.db.query(Schedule).filter(
            Schedule.venue_id == venue_id,
            Schedule.status.in_([ScheduleStatus.CONFIRMED, ScheduleStatus.PROPOSED]),
            Schedule.start_time < end_time,
            Schedule.end_time > start_time
        )
        if exclude_schedule_id:
            query = query.filter(Schedule.id != exclude_schedule_id)
        
        conflicts = query.all()
        return len(conflicts) == 0

    def check_athlete_conflicts(
        self, athlete_id: int, start_time: datetime, end_time: datetime,
        exclude_schedule_id: Optional[int] = None
    ) -> List[Schedule]:
        registrations = self.db.query(Registration).filter(
            Registration.athlete_id == athlete_id,
            Registration.status == RegistrationStatus.APPROVED
        ).all()
        
        category_ids = [r.category_id for r in registrations]
        query = self.db.query(Schedule).filter(
            Schedule.category_id.in_(category_ids),
            Schedule.status.in_([ScheduleStatus.CONFIRMED, ScheduleStatus.PROPOSED]),
            Schedule.start_time < end_time,
            Schedule.end_time > start_time
        )
        if exclude_schedule_id:
            query = query.filter(Schedule.id != exclude_schedule_id)
        
        return query.all()

    def detect_conflicts(self, schedule: Schedule) -> Tuple[bool, List[str]]:
        issues = []

        venue_available = self.check_venue_availability(
            schedule.venue_id, schedule.start_time, schedule.end_time,
            schedule.id
        )
        if not venue_available:
            issues.append("场馆时间冲突")

        registrations = self.db.query(Registration).filter(
            Registration.category_id == schedule.category_id,
            Registration.status == RegistrationStatus.APPROVED
        ).all()

        athlete_conflicts = {}
        for reg in registrations:
            conflicts = self.check_athlete_conflicts(
                reg.athlete_id, schedule.start_time, schedule.end_time,
                schedule.id
            )
            if conflicts:
                athlete_conflicts[reg.athlete_id] = [c.id for c in conflicts]

        if athlete_conflicts:
            issues.append(f"运动员兼项冲突: {len(athlete_conflicts)} 名运动员受影响")

        return len(issues) == 0, issues

    def find_alternative_slots(
        self, category_id: int, venue_id: int,
        preferred_date: datetime, days_range: int = 7
    ) -> List[Dict]:
        category = self.db.query(EventCategory).filter(EventCategory.id == category_id).first()
        if not category:
            return []

        duration = timedelta(minutes=category.estimated_duration)
        alternatives = []

        for day_offset in range(-days_range, days_range + 1):
            check_date = preferred_date + timedelta(days=day_offset)
            for hour in range(8, 20):
                start_time = check_date.replace(hour=hour, minute=0, second=0)
                end_time = start_time + duration

                if self.check_venue_availability(venue_id, start_time, end_time):
                    category_conflicts = self._check_category_schedule_conflicts(
                        category_id, start_time, end_time
                    )
                    alternatives.append({
                        "start_time": start_time,
                        "end_time": end_time,
                        "venue_available": True,
                        "athlete_conflict_count": category_conflicts
                    })

        alternatives.sort(key=lambda x: (x["athlete_conflict_count"], abs(x["start_time"] - preferred_date)))
        return alternatives[:10]

    def _check_category_schedule_conflicts(
        self, category_id: int, start_time: datetime, end_time: datetime
    ) -> int:
        registrations = self.db.query(Registration).filter(
            Registration.category_id == category_id,
            Registration.status == RegistrationStatus.APPROVED
        ).all()

        conflict_count = 0
        for reg in registrations:
            conflicts = self.check_athlete_conflicts(reg.athlete_id, start_time, end_time)
            if conflicts:
                conflict_count += 1

        return conflict_count

    def create_schedule(
        self, event_id: int, category_id: int, venue_id: int,
        start_time: datetime, end_time: datetime,
        round_number: int = 1, group_name: Optional[str] = None
    ) -> Schedule:
        schedule = Schedule(
            event_id=event_id,
            category_id=category_id,
            venue_id=venue_id,
            start_time=start_time,
            end_time=end_time,
            round_number=round_number,
            group_name=group_name,
            status=ScheduleStatus.PROPOSED
        )

        has_conflicts, issues = self.detect_conflicts(schedule)
        schedule.has_conflicts = not has_conflicts
        schedule.conflict_notes = json.dumps(issues, ensure_ascii=False) if issues else None

        self.db.add(schedule)
        self.db.commit()
        self.db.refresh(schedule)
        return schedule

    def auto_generate_schedules(self, event_id: int) -> List[Schedule]:
        event = self.db.query(Event).filter(Event.id == event_id).first()
        if not event:
            raise ValueError("赛事不存在")

        categories = self.db.query(EventCategory).filter(EventCategory.event_id == event_id).all()
        venues = self.db.query(Venue).filter(Venue.is_active == True).all()

        if not categories or not venues:
            return []

        schedules = []
        current_date = event.start_date

        for category in categories:
            venue = self._select_venue_for_category(category, venues)
            if not venue:
                continue

            for round_num in range(1, category.rounds + 1):
                duration = timedelta(minutes=category.estimated_duration)
                scheduled = False

                for day_offset in range(0, (event.end_date - event.start_date).days + 1):
                    check_date = event.start_date + timedelta(days=day_offset)
                    for hour in range(8, 20):
                        start_time = check_date.replace(hour=hour, minute=0, second=0)
                        end_time = start_time + duration

                        if start_time < event.start_date or end_time > event.end_date:
                            continue

                        if self.check_venue_availability(venue.id, start_time, end_time):
                            category_conflicts = self._check_category_schedule_conflicts(
                                category.id, start_time, end_time
                            )
                            if category_conflicts == 0:
                                schedule = self.create_schedule(
                                    event_id=event_id,
                                    category_id=category.id,
                                    venue_id=venue.id,
                                    start_time=start_time,
                                    end_time=end_time,
                                    round_number=round_num,
                                    group_name=f"第{round_num}轮"
                                )
                                schedules.append(schedule)
                                scheduled = True
                                break
                    if scheduled:
                        break

        return schedules

    def _select_venue_for_category(
        self, category: EventCategory, venues: List[Venue]
    ) -> Optional[Venue]:
        for venue in venues:
            if venue.sport_types and category.sport_type in venue.sport_types:
                return venue
        return venues[0] if venues else None

    def confirm_schedule(self, schedule_id: int) -> Schedule:
        schedule = self.db.query(Schedule).filter(Schedule.id == schedule_id).first()
        if not schedule:
            raise ValueError("赛程不存在")

        schedule.status = ScheduleStatus.CONFIRMED
        self.db.commit()
        self.db.refresh(schedule)
        return schedule

    def get_event_schedules(self, event_id: int) -> List[Schedule]:
        return self.db.query(Schedule).filter(
            Schedule.event_id == event_id
        ).order_by(Schedule.start_time).all()

    def get_venue_schedules(self, venue_id: int, start_date: Optional[datetime] = None,
                            end_date: Optional[datetime] = None) -> List[Schedule]:
        query = self.db.query(Schedule).filter(Schedule.venue_id == venue_id)
        if start_date:
            query = query.filter(Schedule.start_time >= start_date)
        if end_date:
            query = query.filter(Schedule.end_time <= end_date)
        return query.order_by(Schedule.start_time).all()

    def get_athlete_schedules(self, athlete_id: int) -> List[Schedule]:
        registrations = self.db.query(Registration).filter(
            Registration.athlete_id == athlete_id,
            Registration.status == RegistrationStatus.APPROVED
        ).all()
        category_ids = [r.category_id for r in registrations]

        return self.db.query(Schedule).filter(
            Schedule.category_id.in_(category_ids),
            Schedule.status.in_([ScheduleStatus.CONFIRMED, ScheduleStatus.PROPOSED])
        ).order_by(Schedule.start_time).all()

    def suggest_reschedule(self, schedule_id: int) -> Dict:
        schedule = self.db.query(Schedule).filter(Schedule.id == schedule_id).first()
        if not schedule:
            raise ValueError("赛程不存在")

        alternatives = self.find_alternative_slots(
            schedule.category_id, schedule.venue_id, schedule.start_time
        )

        return {
            "current_schedule": {
                "id": schedule.id,
                "start_time": schedule.start_time,
                "end_time": schedule.end_time,
                "venue": schedule.venue.name if schedule.venue else None
            },
            "alternatives": alternatives
        }
