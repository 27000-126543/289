import pytest
from datetime import datetime, timedelta


class TestSchedule:
    def test_create_schedule(self, client, auth_headers, test_events, test_venues):
        event = test_events["events"][0]
        category = test_events["categories"][0]
        venue = test_venues[0]
        
        start_time = datetime(2026, 7, 17, 10, 0, 0)
        end_time = start_time + timedelta(minutes=120)
        
        response = client.post(
            "/api/v1/events/schedules",
            json={
                "event_id": event.id,
                "category_id": category.id,
                "venue_id": venue.id,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "round_number": 1,
                "group_name": "测试组"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["event_id"] == event.id
        assert data["category_id"] == category.id
        assert data["venue_id"] == venue.id
        assert data["status"] == "proposed"

    def test_create_schedule_venue_conflict(self, client, auth_headers, test_events, test_venues, test_schedules):
        event = test_events["events"][0]
        category = test_events["categories"][0]
        venue = test_venues[0]
        
        start_time = datetime(2026, 7, 16, 10, 0, 0)
        end_time = start_time + timedelta(minutes=120)
        
        response = client.post(
            "/api/v1/events/schedules",
            json={
                "event_id": event.id,
                "category_id": category.id,
                "venue_id": venue.id,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "round_number": 3,
                "group_name": "冲突测试组"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["has_conflicts"] == True

    def test_get_event_schedules(self, client, auth_headers, test_events, test_schedules):
        event = test_events["events"][0]
        
        response = client.get(
            f"/api/v1/events/{event.id}/schedules",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2

    def test_confirm_schedule(self, client, auth_headers, test_schedules):
        schedule = test_schedules[1]
        
        response = client.put(
            f"/api/v1/events/schedules/{schedule.id}/confirm",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "confirmed"

    def test_auto_generate_schedules(self, client, auth_headers, test_events, test_venues):
        event = test_events["events"][0]
        
        response = client.post(
            f"/api/v1/events/{event.id}/schedules/auto-generate",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        
        for schedule in data:
            assert schedule["event_id"] == event.id
            assert "start_time" in schedule
            assert "end_time" in schedule

    def test_suggest_reschedule(self, client, auth_headers, test_schedules):
        schedule = test_schedules[0]
        
        response = client.get(
            f"/api/v1/events/schedules/{schedule.id}/suggest-reschedule",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "current_schedule" in data
        assert "alternatives" in data
        assert isinstance(data["alternatives"], list)

    def test_get_venue_schedules(self, client, auth_headers, test_venues, test_schedules):
        venue = test_venues[0]
        
        response = client.get(
            f"/api/v1/events/venues/{venue.id}/schedules",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2

    def test_get_athlete_schedules(self, client, auth_headers, test_athletes, test_events, test_schedules, db_session):
        from app.models.athlete import Registration, RegistrationStatus
        athlete = test_athletes[0]
        category = test_events["categories"][0]
        event = test_events["events"][0]
        
        reg = Registration(
            athlete_id=athlete.id,
            event_id=event.id,
            category_id=category.id,
            status=RegistrationStatus.APPROVED
        )
        db_session.add(reg)
        db_session.commit()
        
        response = client.get(
            f"/api/v1/events/athletes/{athlete.id}/schedules",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_schedule_by_id(self, client, auth_headers, test_schedules):
        schedule = test_schedules[0]
        
        response = client.get(
            f"/api/v1/events/schedules/{schedule.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == schedule.id
        assert data["group_name"] == "预赛"
