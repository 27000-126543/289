import pytest
from datetime import datetime


class TestResult:
    def test_create_result(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        athlete = test_athletes[0]
        
        response = client.post(
            "/api/v1/results/",
            json={
                "event_id": event.id,
                "schedule_id": schedule.id,
                "athlete_id": athlete.id,
                "result_value": 10.15,
                "result_unit": "秒",
                "position": 1,
                "recorded_by": test_users["referee"].id
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["event_id"] == event.id
        assert data["athlete_id"] == athlete.id
        assert data["result_value"] == 10.15
        assert data["status"] == "preliminary"
        assert data["is_pb"] == True
        assert data["is_sb"] == True

    def test_create_result_auto_foul_detection(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        athlete = test_athletes[0]
        
        response = client.post(
            "/api/v1/results/",
            json={
                "event_id": event.id,
                "schedule_id": schedule.id,
                "athlete_id": athlete.id,
                "result_value": 0.05,
                "result_unit": "秒",
                "position": 1,
                "recorded_by": test_users["referee"].id
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["result_value"] == 0.05
        
        result_id = data["id"]
        fouls_response = client.get(
            f"/api/v1/results/{result_id}/fouls",
            headers=auth_headers
        )
        
        assert fouls_response.status_code == 200
        fouls_data = fouls_response.json()
        assert isinstance(fouls_data, list)

    def test_get_schedule_results(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        
        for i, athlete in enumerate(test_athletes[:2]):
            client.post(
                "/api/v1/results/",
                json={
                    "event_id": event.id,
                    "schedule_id": schedule.id,
                    "athlete_id": athlete.id,
                    "result_value": 10.15 + i * 0.1,
                    "result_unit": "秒",
                    "position": i + 1,
                    "recorded_by": test_users["referee"].id
                },
                headers=auth_headers
            )
        
        response = client.get(
            f"/api/v1/results/schedule/{schedule.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2

    def test_get_athlete_results(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        athlete = test_athletes[0]
        
        client.post(
            "/api/v1/results/",
            json={
                "event_id": event.id,
                "schedule_id": schedule.id,
                "athlete_id": athlete.id,
                "result_value": 10.15,
                "result_unit": "秒",
                "position": 1,
                "recorded_by": test_users["referee"].id
            },
            headers=auth_headers
        )
        
        response = client.get(
            f"/api/v1/results/athlete/{athlete.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_add_foul(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        athlete = test_athletes[0]
        
        result_response = client.post(
            "/api/v1/results/",
            json={
                "event_id": event.id,
                "schedule_id": schedule.id,
                "athlete_id": athlete.id,
                "result_value": 10.15,
                "result_unit": "秒",
                "position": 1,
                "recorded_by": test_users["referee"].id
            },
            headers=auth_headers
        )
        result_id = result_response.json()["id"]
        
        foul_response = client.post(
            "/api/v1/results/fouls",
            json={
                "result_id": result_id,
                "foul_type": "false_start",
                "description": "抢跑犯规",
                "auto_detected": False,
                "detected_by": test_users["referee"].id
            },
            headers=auth_headers
        )
        
        assert foul_response.status_code == 200
        foul_data = foul_response.json()
        assert foul_data["result_id"] == result_id
        assert foul_data["foul_type"] == "false_start"

    def test_finalize_results(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        
        for i, athlete in enumerate(test_athletes[:2]):
            client.post(
                "/api/v1/results/",
                json={
                    "event_id": event.id,
                    "schedule_id": schedule.id,
                    "athlete_id": athlete.id,
                    "result_value": 10.15 + i * 0.1,
                    "result_unit": "秒",
                    "position": i + 1,
                    "recorded_by": test_users["referee"].id
                },
                headers=auth_headers
            )
        
        response = client.put(
            f"/api/v1/results/schedule/{schedule.id}/finalize",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2
        
        results_response = client.get(
            f"/api/v1/results/schedule/{schedule.id}",
            headers=auth_headers
        )
        assert results_response.status_code == 200
        finalized_results = results_response.json()
        for result in finalized_results:
            assert result["status"] == "official"

    def test_generate_advancements(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        category = test_events["categories"][0]
        
        for i, athlete in enumerate(test_athletes[:2]):
            client.post(
                "/api/v1/results/",
                json={
                    "event_id": event.id,
                    "schedule_id": schedule.id,
                    "athlete_id": athlete.id,
                    "result_value": 10.15 + i * 0.1,
                    "result_unit": "秒",
                    "position": i + 1,
                    "recorded_by": test_users["referee"].id
                },
                headers=auth_headers
            )
        
        client.put(
            f"/api/v1/results/schedule/{schedule.id}/finalize",
            headers=auth_headers
        )
        
        response = client.post(
            "/api/v1/results/advancements",
            json={
                "from_schedule_id": schedule.id,
                "to_category_id": category.id,
                "advancement_type": "by_rank",
                "qualifier_count": 2
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for advancement in data:
            assert advancement["advanced"] == True

    def test_get_advancement_list(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        category = test_events["categories"][0]
        
        for i, athlete in enumerate(test_athletes[:2]):
            client.post(
                "/api/v1/results/",
                json={
                    "event_id": event.id,
                    "schedule_id": schedule.id,
                    "athlete_id": athlete.id,
                    "result_value": 10.15 + i * 0.1,
                    "result_unit": "秒",
                    "position": i + 1,
                    "recorded_by": test_users["referee"].id
                },
                headers=auth_headers
            )
        
        client.put(
            f"/api/v1/results/schedule/{schedule.id}/finalize",
            headers=auth_headers
        )
        
        client.post(
            "/api/v1/results/advancements",
            json={
                "from_schedule_id": schedule.id,
                "to_category_id": category.id,
                "advancement_type": "by_rank",
                "qualifier_count": 2
            },
            headers=auth_headers
        )
        
        response = client.get(
            f"/api/v1/results/schedule/{schedule.id}/advancements",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "schedule_id" in data
        assert "total_advanced" in data
        assert "advancements" in data

    def test_lock_results(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        
        for i, athlete in enumerate(test_athletes[:2]):
            client.post(
                "/api/v1/results/",
                json={
                    "event_id": event.id,
                    "schedule_id": schedule.id,
                    "athlete_id": athlete.id,
                    "result_value": 10.15 + i * 0.1,
                    "result_unit": "秒",
                    "position": i + 1,
                    "recorded_by": test_users["referee"].id
                },
                headers=auth_headers
            )
        
        response = client.put(
            f"/api/v1/results/schedule/{schedule.id}/lock",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "成绩已锁定"

    def test_update_result(self, client, auth_headers, test_events, test_schedules, test_athletes, test_users):
        event = test_events["events"][0]
        schedule = test_schedules[0]
        athlete = test_athletes[0]
        
        result_response = client.post(
            "/api/v1/results/",
            json={
                "event_id": event.id,
                "schedule_id": schedule.id,
                "athlete_id": athlete.id,
                "result_value": 10.15,
                "result_unit": "秒",
                "position": 1,
                "recorded_by": test_users["referee"].id
            },
            headers=auth_headers
        )
        result_id = result_response.json()["id"]
        
        update_response = client.put(
            f"/api/v1/results/{result_id}",
            json={
                "result_value": 10.10,
                "notes": "修正成绩"
            },
            headers=auth_headers
        )
        
        assert update_response.status_code == 200
        data = update_response.json()
        assert data["result_value"] == 10.10
        assert data["notes"] == "修正成绩"
