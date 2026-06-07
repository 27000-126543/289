import pytest
from datetime import datetime, timedelta


class TestDoping:
    def test_generate_random_tests(self, client, auth_headers, test_events, test_athletes, test_users, db_session):
        from app.models.athlete import Registration, RegistrationStatus
        event = test_events["events"][0]
        category = test_events["categories"][0]
        
        for athlete in test_athletes:
            reg = Registration(
                athlete_id=athlete.id,
                event_id=event.id,
                category_id=category.id,
                status=RegistrationStatus.APPROVED
            )
            db_session.add(reg)
        db_session.commit()
        
        response = client.post(
            "/api/v1/doping/tests/random",
            json={
                "event_id": event.id,
                "test_type": "random",
                "ratio": 0.5
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for test in data:
            assert test["event_id"] == event.id
            assert test["status"] == "pending"
            assert test["test_type"] == "random"

    def test_generate_targeted_test(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["athlete_id"] == athlete.id
        assert data["status"] == "pending"
        assert data["test_type"] == "targeted"

    def test_collect_sample(self, client, auth_headers, test_athletes, test_events, test_users):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        collect_response = client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        assert collect_response.status_code == 200
        data = collect_response.json()
        assert data["status"] == "sample_collected"
        assert data["collected_at"] is not None

    def test_submit_lab_result_negative(self, client, auth_headers, test_athletes, test_events, test_users):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        result_response = client.put(
            f"/api/v1/doping/tests/{test_id}/lab-result",
            json={
                "test_result": "negative",
                "substances_found": None,
                "lab_report_url": "http://example.com/report.pdf"
            },
            headers=auth_headers
        )
        
        assert result_response.status_code == 200
        data = result_response.json()
        assert data["status"] == "negative"
        assert data["test_result"] == "negative"

    def test_submit_lab_result_positive(self, client, auth_headers, test_athletes, test_events, test_users):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        result_response = client.put(
            f"/api/v1/doping/tests/{test_id}/lab-result",
            json={
                "test_result": "positive",
                "substances_found": "EPO",
                "lab_report_url": "http://example.com/report.pdf"
            },
            headers=auth_headers
        )
        
        assert result_response.status_code == 200
        data = result_response.json()
        assert data["status"] == "positive"
        assert data["test_result"] == "positive"
        assert data["substances_found"] == "EPO"

    def test_get_pending_approvals(self, client, auth_headers, test_athletes, test_events, test_users):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/lab-result",
            json={
                "test_result": "positive",
                "substances_found": "EPO"
            },
            headers=auth_headers
        )
        
        response = client.get(
            "/api/v1/doping/approvals/pending",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_process_approval_coach(self, client, auth_headers, test_athletes, test_events, test_users, db_session):
        from app.models.doping import DopingApproval, ApprovalLevel
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/lab-result",
            json={
                "test_result": "positive",
                "substances_found": "EPO"
            },
            headers=auth_headers
        )
        
        approval = db_session.query(DopingApproval).filter(
            DopingApproval.doping_test_id == test_id,
            DopingApproval.level == ApprovalLevel.COACH
        ).first()
        
        assert approval is not None
        
        process_response = client.put(
            f"/api/v1/doping/approvals/{approval.id}",
            json={
                "approved": True,
                "decision_notes": "同意阳性结果"
            },
            headers=auth_headers
        )
        
        assert process_response.status_code == 200
        data = process_response.json()
        assert data["status"] == "approved"
        assert data["decision_notes"] == "同意阳性结果"

    def test_check_timeout_approvals(self, client, auth_headers, test_athletes, test_events, test_users, db_session):
        from app.models.doping import DopingApproval, ApprovalLevel, ApprovalStatus
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/lab-result",
            json={
                "test_result": "positive",
                "substances_found": "EPO"
            },
            headers=auth_headers
        )
        
        approval = db_session.query(DopingApproval).filter(
            DopingApproval.doping_test_id == test_id,
            DopingApproval.level == ApprovalLevel.COACH
        ).first()
        
        approval.deadline_at = datetime.utcnow() - timedelta(hours=3)
        db_session.commit()
        
        response = client.post(
            "/api/v1/doping/approvals/check-timeouts",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "timed_out_count" in data
        assert "summary" in data
        assert data["summary"]["total_timed_out"] >= 1

    def test_send_reminders(self, client, auth_headers, test_athletes, test_events, test_users, db_session):
        from app.models.doping import DopingApproval, ApprovalLevel
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/lab-result",
            json={
                "test_result": "positive",
                "substances_found": "EPO"
            },
            headers=auth_headers
        )
        
        approval = db_session.query(DopingApproval).filter(
            DopingApproval.doping_test_id == test_id,
            DopingApproval.level == ApprovalLevel.COACH
        ).first()
        
        approval.deadline_at = datetime.utcnow() + timedelta(minutes=15)
        db_session.commit()
        
        response = client.post(
            "/api/v1/doping/approvals/send-reminders",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "reminder_count" in data
        assert "summary" in data

    def test_get_approval_timeline(self, client, auth_headers, test_athletes, test_events, test_users, db_session):
        from app.models.doping import DopingApproval, ApprovalLevel
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        test_response = client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        test_id = test_response.json()["id"]
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/collect",
            headers=auth_headers
        )
        
        client.put(
            f"/api/v1/doping/tests/{test_id}/lab-result",
            json={
                "test_result": "positive",
                "substances_found": "EPO"
            },
            headers=auth_headers
        )
        
        approval = db_session.query(DopingApproval).filter(
            DopingApproval.doping_test_id == test_id,
            DopingApproval.level == ApprovalLevel.COACH
        ).first()
        
        response = client.get(
            f"/api/v1/doping/approvals/{approval.id}/timeline",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "approval_id" in data
        assert "timeline" in data
        assert isinstance(data["timeline"], list)
        assert len(data["timeline"]) >= 1

    def test_get_athlete_tests(self, client, auth_headers, test_athletes, test_events):
        athlete = test_athletes[0]
        event = test_events["events"][0]
        
        client.post(
            "/api/v1/doping/tests/targeted",
            json={
                "athlete_id": athlete.id,
                "event_id": event.id,
                "test_type": "targeted"
            },
            headers=auth_headers
        )
        
        response = client.get(
            f"/api/v1/doping/tests?athlete_id={athlete.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_get_active_suspensions(self, client, auth_headers):
        response = client.get(
            "/api/v1/doping/suspensions/active",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_check_athlete_suspension(self, client, auth_headers, test_athletes):
        athlete = test_athletes[0]
        
        response = client.get(
            f"/api/v1/doping/athletes/{athlete.id}/suspended",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "athlete_id" in data
        assert "is_suspended" in data
        assert data["is_suspended"] == False
