from sqlalchemy.orm import Session
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta

from app.models.venue_resource import (
    VenueResource, ResourceType,
    ResourceBooking, BookingStatus
)
from app.models.event import Venue, Event, Schedule, ScheduleStatus


class VenueService:
    def __init__(self, db: Session):
        self.db = db

    def check_resource_availability(
        self, resource_id: int, start_time: datetime, end_time: datetime,
        exclude_booking_id: Optional[int] = None
    ) -> Tuple[int, int]:
        resource = self.db.query(VenueResource).filter(VenueResource.id == resource_id).first()
        if not resource:
            return 0, 0

        bookings = self.db.query(ResourceBooking).filter(
            ResourceBooking.resource_id == resource_id,
            ResourceBooking.status.in_([
                BookingStatus.CONFIRMED,
                BookingStatus.IN_USE,
                BookingStatus.PENDING
            ]),
            ResourceBooking.start_time < end_time,
            ResourceBooking.end_time > start_time
        )
        if exclude_booking_id:
            bookings = bookings.filter(ResourceBooking.id != exclude_booking_id)

        booked_quantity = sum(b.quantity for b in bookings.all())
        available = resource.available_quantity - booked_quantity

        return max(0, available), resource.available_quantity

    def get_venue_resources(
        self, venue_id: int, resource_type: Optional[ResourceType] = None
    ) -> List[VenueResource]:
        query = self.db.query(VenueResource).filter(
            VenueResource.venue_id == venue_id,
            VenueResource.is_active == True
        )
        if resource_type:
            query = query.filter(VenueResource.resource_type == resource_type)
        return query.all()

    def create_resource(
        self, venue_id: int, name: str, resource_type: ResourceType,
        quantity: int, description: Optional[str] = None
    ) -> VenueResource:
        resource = VenueResource(
            venue_id=venue_id,
            name=name,
            resource_type=resource_type,
            quantity=quantity,
            available_quantity=quantity,
            description=description
        )
        self.db.add(resource)
        self.db.commit()
        self.db.refresh(resource)
        return resource

    def book_resource(
        self, resource_id: int, venue_id: int, start_time: datetime, end_time: datetime,
        booked_by: int, quantity: int = 1, event_id: Optional[int] = None,
        schedule_id: Optional[int] = None, notes: Optional[str] = None
    ) -> ResourceBooking:
        available, total = self.check_resource_availability(resource_id, start_time, end_time)
        if available < quantity:
            raise ValueError(f"资源不足，当前可用: {available}，需要: {quantity}")

        booking = ResourceBooking(
            resource_id=resource_id,
            venue_id=venue_id,
            event_id=event_id,
            schedule_id=schedule_id,
            booked_by=booked_by,
            quantity=quantity,
            start_time=start_time,
            end_time=end_time,
            status=BookingStatus.PENDING,
            notes=notes
        )

        self.db.add(booking)
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def confirm_booking(self, booking_id: int) -> ResourceBooking:
        booking = self.db.query(ResourceBooking).filter(ResourceBooking.id == booking_id).first()
        if not booking:
            raise ValueError("预订记录不存在")

        booking.status = BookingStatus.CONFIRMED
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def cancel_booking(self, booking_id: int) -> ResourceBooking:
        booking = self.db.query(ResourceBooking).filter(ResourceBooking.id == booking_id).first()
        if not booking:
            raise ValueError("预订记录不存在")

        booking.status = BookingStatus.CANCELLED
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def mark_booking_in_use(self, booking_id: int) -> ResourceBooking:
        booking = self.db.query(ResourceBooking).filter(ResourceBooking.id == booking_id).first()
        if not booking:
            raise ValueError("预订记录不存在")

        booking.status = BookingStatus.IN_USE
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def complete_booking(self, booking_id: int) -> ResourceBooking:
        booking = self.db.query(ResourceBooking).filter(ResourceBooking.id == booking_id).first()
        if not booking:
            raise ValueError("预订记录不存在")

        booking.status = BookingStatus.COMPLETED
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def auto_allocate_resources_for_schedule(self, schedule_id: int) -> List[ResourceBooking]:
        schedule = self.db.query(Schedule).filter(Schedule.id == schedule_id).first()
        if not schedule:
            raise ValueError("赛程不存在")

        venue_resources = self.get_venue_resources(schedule.venue_id)
        bookings = []

        for resource in venue_resources:
            if resource.resource_type in [ResourceType.EQUIPMENT, ResourceType.MEDICAL]:
                try:
                    booking = self.book_resource(
                        resource_id=resource.id,
                        venue_id=schedule.venue_id,
                        start_time=schedule.start_time,
                        end_time=schedule.end_time,
                        booked_by=1,
                        quantity=1,
                        event_id=schedule.event_id,
                        schedule_id=schedule_id,
                        notes=f"自动分配: {schedule.category.name if schedule.category else ''}"
                    )
                    booking.status = BookingStatus.CONFIRMED
                    bookings.append(booking)
                except ValueError:
                    pass

        self.db.commit()
        return bookings

    def get_venue_booking_summary(
        self, venue_id: int, start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        if not start_date:
            start_date = datetime.now().replace(hour=0, minute=0, second=0)
        if not end_date:
            end_date = start_date + timedelta(days=7)

        resources = self.get_venue_resources(venue_id)
        bookings = self.db.query(ResourceBooking).filter(
            ResourceBooking.venue_id == venue_id,
            ResourceBooking.start_time >= start_date,
            ResourceBooking.end_time <= end_date
        ).all()

        resource_usage = {}
        for resource in resources:
            resource_bookings = [b for b in bookings if b.resource_id == resource.id]
            total_booked_hours = sum(
                (b.end_time - b.start_time).total_seconds() / 3600
                for b in resource_bookings
                if b.status in [BookingStatus.CONFIRMED, BookingStatus.IN_USE]
            )
            resource_usage[resource.id] = {
                "name": resource.name,
                "type": resource.resource_type.value,
                "total_quantity": resource.quantity,
                "bookings_count": len(resource_bookings),
                "total_booked_hours": round(total_booked_hours, 2)
            }

        return {
            "venue_id": venue_id,
            "period": {"start": start_date, "end": end_date},
            "total_resources": len(resources),
            "total_bookings": len(bookings),
            "resource_usage": resource_usage
        }

    def get_event_resource_bookings(self, event_id: int) -> List[ResourceBooking]:
        return self.db.query(ResourceBooking).filter(
            ResourceBooking.event_id == event_id
        ).order_by(ResourceBooking.start_time).all()

    def get_resource_bookings(
        self, resource_id: int, start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[ResourceBooking]:
        query = self.db.query(ResourceBooking).filter(ResourceBooking.resource_id == resource_id)
        if start_date:
            query = query.filter(ResourceBooking.start_time >= start_date)
        if end_date:
            query = query.filter(ResourceBooking.end_time <= end_date)
        return query.order_by(ResourceBooking.start_time).all()

    def get_schedule_bookings(self, schedule_id: int) -> List[ResourceBooking]:
        return self.db.query(ResourceBooking).filter(
            ResourceBooking.schedule_id == schedule_id
        ).all()

    def update_resource(
        self, resource_id: int, name: Optional[str] = None,
        quantity: Optional[int] = None, description: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> VenueResource:
        resource = self.db.query(VenueResource).filter(VenueResource.id == resource_id).first()
        if not resource:
            raise ValueError("资源不存在")

        if name is not None:
            resource.name = name
        if quantity is not None:
            diff = quantity - resource.quantity
            resource.quantity = quantity
            resource.available_quantity = max(0, resource.available_quantity + diff)
        if description is not None:
            resource.description = description
        if is_active is not None:
            resource.is_active = is_active

        self.db.commit()
        self.db.refresh(resource)
        return resource

    def update_resource_allocation_by_schedule_status(self, schedule_id: int) -> Dict:
        schedule = self.db.query(Schedule).filter(Schedule.id == schedule_id).first()
        if not schedule:
            raise ValueError("赛程不存在")

        bookings = self.get_schedule_bookings(schedule_id)
        now = datetime.utcnow()
        result = {
            "schedule_id": schedule_id,
            "schedule_status": schedule.status.value,
            "schedule_start": schedule.start_time,
            "schedule_end": schedule.end_time,
            "bookings_updated": 0,
            "details": []
        }

        for booking in bookings:
            detail = {"booking_id": booking.id, "resource_id": booking.resource_id}
            
            if schedule.status == ScheduleStatus.CANCELLED:
                if booking.status in [BookingStatus.PENDING, BookingStatus.CONFIRMED]:
                    booking.status = BookingStatus.CANCELLED
                    detail["action"] = "cancelled"
                    detail["reason"] = "赛程已取消"
                    result["bookings_updated"] += 1
            elif schedule.status == ScheduleStatus.CONFIRMED:
                if now >= schedule.start_time and now <= schedule.end_time:
                    if booking.status == BookingStatus.CONFIRMED:
                        booking.status = BookingStatus.IN_USE
                        detail["action"] = "marked_in_use"
                        detail["reason"] = "比赛进行中，资源已投入使用"
                        result["bookings_updated"] += 1
                elif now > schedule.end_time:
                    if booking.status in [BookingStatus.CONFIRMED, BookingStatus.IN_USE]:
                        booking.status = BookingStatus.COMPLETED
                        detail["action"] = "completed"
                        detail["reason"] = "比赛已结束，资源使用完成"
                        result["bookings_updated"] += 1
            elif schedule.status == ScheduleStatus.IN_PROGRESS:
                if booking.status == BookingStatus.CONFIRMED:
                    booking.status = BookingStatus.IN_USE
                    detail["action"] = "marked_in_use"
                    detail["reason"] = "比赛进行中"
                    result["bookings_updated"] += 1
            elif schedule.status == ScheduleStatus.MODIFIED:
                detail["action"] = "review_needed"
                detail["reason"] = "赛程已调整，请检查资源分配"
            
            result["details"].append(detail)

        self.db.commit()
        return result

    def dynamic_adjust_resources(self, event_id: int) -> Dict:
        event = self.db.query(Event).filter(Event.id == event_id).first()
        if not event:
            raise ValueError("赛事不存在")

        schedules = self.db.query(Schedule).filter(Schedule.event_id == event_id).all()
        now = datetime.utcnow()
        adjustment_result = {
            "event_id": event_id,
            "total_schedules": len(schedules),
            "in_progress": 0,
            "upcoming": 0,
            "completed": 0,
            "cancelled": 0,
            "resources_released": 0,
            "resources_allocated": 0,
            "conflicts_found": 0,
            "adjustments": []
        }

        for schedule in schedules:
            if schedule.start_time <= now <= schedule.end_time and schedule.status == ScheduleStatus.CONFIRMED:
                schedule.status = ScheduleStatus.IN_PROGRESS
                adjustment_result["in_progress"] += 1
                result = self.update_resource_allocation_by_schedule_status(schedule.id)
                adjustment_result["adjustments"].append({
                    "schedule_id": schedule.id,
                    "action": "marked_in_progress",
                    "bookings_updated": result["bookings_updated"]
                })
            elif now < schedule.start_time and schedule.status == ScheduleStatus.PROPOSED:
                adjustment_result["upcoming"] += 1
            elif now > schedule.end_time and schedule.status in [ScheduleStatus.CONFIRMED, ScheduleStatus.IN_PROGRESS]:
                schedule.status = ScheduleStatus.COMPLETED
                adjustment_result["completed"] += 1
                result = self.update_resource_allocation_by_schedule_status(schedule.id)
                adjustment_result["resources_released"] += result["bookings_updated"]
                adjustment_result["adjustments"].append({
                    "schedule_id": schedule.id,
                    "action": "completed_and_released",
                    "resources_released": result["bookings_updated"]
                })
            elif schedule.status == ScheduleStatus.CANCELLED:
                adjustment_result["cancelled"] += 1

        self.db.commit()
        return adjustment_result

    def get_resource_usage_forecast(self, venue_id: int, hours: int = 24) -> Dict:
        now = datetime.utcnow()
        end_time = now + timedelta(hours=hours)
        
        resources = self.get_venue_resources(venue_id)
        forecast = {
            "venue_id": venue_id,
            "forecast_period_hours": hours,
            "start_time": now,
            "end_time": end_time,
            "resources": {}
        }

        for resource in resources:
            bookings = self.db.query(ResourceBooking).filter(
                ResourceBooking.resource_id == resource.id,
                ResourceBooking.start_time < end_time,
                ResourceBooking.end_time > now,
                ResourceBooking.status.in_([BookingStatus.CONFIRMED, BookingStatus.IN_USE])
            ).all()

            hourly_usage = []
            current_time = now
            while current_time < end_time:
                hour_end = current_time + timedelta(hours=1)
                overlapping_bookings = [
                    b for b in bookings
                    if b.start_time < hour_end and b.end_time > current_time
                ]
                used_quantity = sum(b.quantity for b in overlapping_bookings)
                utilization_rate = (used_quantity / resource.quantity * 100) if resource.quantity > 0 else 0
                
                hourly_usage.append({
                    "hour": current_time.strftime("%Y-%m-%d %H:00"),
                    "used_quantity": used_quantity,
                    "available_quantity": resource.quantity - used_quantity,
                    "utilization_rate": round(utilization_rate, 2)
                })
                current_time = hour_end

            forecast["resources"][resource.id] = {
                "name": resource.name,
                "type": resource.resource_type.value,
                "total_quantity": resource.quantity,
                "peak_utilization": max(h["utilization_rate"] for h in hourly_usage) if hourly_usage else 0,
                "avg_utilization": round(sum(h["utilization_rate"] for h in hourly_usage) / len(hourly_usage), 2) if hourly_usage else 0,
                "hourly_forecast": hourly_usage
            }

        return forecast

    def reallocate_resources_on_conflict(self, schedule_id: int) -> Dict:
        schedule = self.db.query(Schedule).filter(Schedule.id == schedule_id).first()
        if not schedule:
            raise ValueError("赛程不存在")

        existing_bookings = self.get_schedule_bookings(schedule_id)
        conflict_analysis = {
            "schedule_id": schedule_id,
            "has_conflicts": False,
            "conflicts": [],
            "reallocations": [],
            "alternative_suggestions": []
        }

        for booking in existing_bookings:
            if booking.status in [BookingStatus.CONFIRMED, BookingStatus.IN_USE]:
                available, total = self.check_resource_availability(
                    booking.resource_id, booking.start_time, booking.end_time, booking.id
                )
                if available < 0:
                    conflict_analysis["has_conflicts"] = True
                    conflict_analysis["conflicts"].append({
                        "resource_id": booking.resource_id,
                        "booking_id": booking.id,
                        "overbooked_by": abs(available)
                    })

                    alternate_resources = self.db.query(VenueResource).filter(
                        VenueResource.venue_id == schedule.venue_id,
                        VenueResource.resource_type == booking.resource.resource_type,
                        VenueResource.id != booking.resource_id,
                        VenueResource.is_active == True
                    ).all()

                    for alt_resource in alternate_resources:
                        alt_available, _ = self.check_resource_availability(
                            alt_resource.id, booking.start_time, booking.end_time
                        )
                        if alt_available >= booking.quantity:
                            conflict_analysis["alternative_suggestions"].append({
                                "original_resource_id": booking.resource_id,
                                "alternative_resource_id": alt_resource.id,
                                "alternative_resource_name": alt_resource.name,
                                "available_quantity": alt_available
                            })
                            break

        if conflict_analysis["alternative_suggestions"]:
            for suggestion in conflict_analysis["alternative_suggestions"][:1]:
                original_bookings = [c for c in conflict_analysis["conflicts"]
                                    if c["resource_id"] == suggestion["original_resource_id"]]
                if original_bookings:
                    original_booking = self.db.query(ResourceBooking).filter(
                        ResourceBooking.id == original_bookings[0]["booking_id"]
                    ).first()
                    if original_booking:
                        original_booking.resource_id = suggestion["alternative_resource_id"]
                        conflict_analysis["reallocations"].append({
                            "from_resource_id": suggestion["original_resource_id"],
                            "to_resource_id": suggestion["alternative_resource_id"],
                            "booking_id": original_booking.id
                        })

        self.db.commit()
        return conflict_analysis

    def get_schedule_resource_status(self, schedule_id: int) -> Dict:
        schedule = self.db.query(Schedule).filter(Schedule.id == schedule_id).first()
        if not schedule:
            raise ValueError("赛程不存在")

        bookings = self.get_schedule_bookings(schedule_id)
        now = datetime.utcnow()
        
        status_summary = {
            "schedule_id": schedule_id,
            "schedule_status": schedule.status.value,
            "is_live": schedule.start_time <= now <= schedule.end_time,
            "progress_percentage": 0,
            "total_resources_booked": len(bookings),
            "resources_in_use": 0,
            "resources_confirmed": 0,
            "resources_completed": 0,
            "resources_cancelled": 0,
            "resource_details": []
        }

        if schedule.start_time and schedule.end_time:
            total_duration = (schedule.end_time - schedule.start_time).total_seconds()
            if total_duration > 0:
                if now < schedule.start_time:
                    status_summary["progress_percentage"] = 0
                elif now > schedule.end_time:
                    status_summary["progress_percentage"] = 100
                else:
                    elapsed = (now - schedule.start_time).total_seconds()
                    status_summary["progress_percentage"] = round((elapsed / total_duration) * 100, 2)

        for booking in bookings:
            resource_info = {
                "booking_id": booking.id,
                "resource_id": booking.resource_id,
                "resource_name": booking.resource.name if booking.resource else None,
                "resource_type": booking.resource.resource_type.value if booking.resource else None,
                "quantity": booking.quantity,
                "status": booking.status.value
            }
            
            if booking.status == BookingStatus.IN_USE:
                status_summary["resources_in_use"] += 1
            elif booking.status == BookingStatus.CONFIRMED:
                status_summary["resources_confirmed"] += 1
            elif booking.status == BookingStatus.COMPLETED:
                status_summary["resources_completed"] += 1
            elif booking.status == BookingStatus.CANCELLED:
                status_summary["resources_cancelled"] += 1
            
            status_summary["resource_details"].append(resource_info)

        return status_summary
