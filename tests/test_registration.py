import pytest
from datetime import datetime


class TestAthleteRegistration:
    def test_check_qualification_passed(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[0]
        category = test_events["categories"][0]
        
        response = client.get(
            f"/api/v1/athletes/check-qualification/{athlete.id}/{category.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["passed"] == True
        assert "种子分" in data["message"] or "达标" in data["message"]
        assert data["seed_score"] > 0

    def test_check_qualification_failed(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[2]
        category = test_events["categories"][2]
        
        response = client.get(
            f"/api/v1/athletes/check-qualification/{athlete.id}/{category.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["passed"] == False

    def test_check_consistency_passed(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        response = client.get(
            f"/api/v1/athletes/check-consistency/{athlete.id}/{event.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["passed"] == True
        assert len(data["issues"]) == 0

    def test_create_registration_qualified(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        category = test_events["categories"][0]
        
        response = client.post(
            "/api/v1/athletes/registrations",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "category_id": category.id
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["athlete_id"] == athlete.id
        assert data["event_id"] == event.id
        assert data["category_id"] == category.id
        assert data["qualification_passed"] == True
        assert data["consistency_check_passed"] == True
        assert data["seed_score"] > 0
        assert data["seed_group"] is not None

    def test_create_registration_duplicate(self, client, auth_headers, test_athletes, test_events, db_session):
        from app.models.athlete import Registration
        athlete = test_athletes[0]
        event = test_events["events"][0]
        category = test_events["categories"][0]
        
        client.post(
            "/api/v1/athletes/registrations",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "category_id": category.id
            },
            headers=auth_headers
        )
        
        response = client.post(
            "/api/v1/athletes/registrations",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "category_id": category.id
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["consistency_check_passed"] == False

    def test_get_athlete_registrations(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        category = test_events["categories"][0]
        
        client.post(
            "/api/v1/athletes/registrations",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "category_id": category.id
            },
            headers=auth_headers
        )
        
        response = client.get(
            f"/api/v1/athletes/{athlete.id}/registrations",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_review_registration(self, client, auth_headers, test_athletes, test_events, test_users):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        category = test_events["categories"][0]
        
        reg_response = client.post(
            "/api/v1/athletes/registrations",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "category_id": category.id
            },
            headers=auth_headers
        )
        reg_id = reg_response.json()["id"]
        
        review_response = client.put(
            f"/api/v1/athletes/registrations/{reg_id}/review",
            json={
                "approved": True,
                "notes": "审核通过"
            },
            headers=auth_headers
        )
        
        assert review_response.status_code == 200
        data = review_response.json()
        assert data["status"] == "approved"
        assert data["review_notes"] == "审核通过"

    def test_get_event_registrations(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        category = test_events["categories"][0]
        
        client.post(
            "/api/v1/athletes/registrations",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "category_id": category.id
            },
            headers=auth_headers
        )
        
        response = client.get(
            f"/api/v1/events/{event.id}/registrations",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
