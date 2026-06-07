import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, get_db
from app.main import app
from app.models.user import User, UserRole
from app.models.athlete import Athlete, AthleteHistory, Gender
from app.models.event import Event, EventCategory, Venue, EventStatus, Schedule, ScheduleStatus
from app.models.venue_resource import VenueResource, ResourceType, ResourceBooking, BookingStatus
from app.core.security import get_password_hash

TEST_DATABASE_URL = "sqlite:///./test_sports_event.db"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_users(db_session):
    users = []
    
    admin = User(
        username="test_admin",
        email="admin@test.com",
        hashed_password=get_password_hash("test123"),
        full_name="测试管理员",
        role=UserRole.ADMIN,
        phone="13800000001",
        organization="测试组委会"
    )
    users.append(admin)
    
    coach = User(
        username="test_coach",
        email="coach@test.com",
        hashed_password=get_password_hash("test123"),
        full_name="测试教练",
        role=UserRole.COACH,
        phone="13800000002",
        organization="测试队"
    )
    users.append(coach)
    
    referee = User(
        username="test_referee",
        email="referee@test.com",
        hashed_password=get_password_hash("test123"),
        full_name="测试裁判",
        role=UserRole.REFEREE,
        phone="13800000003",
        organization="测试裁判委员会"
    )
    users.append(referee)
    
    doctor = User(
        username="test_doctor",
        email="doctor@test.com",
        hashed_password=get_password_hash("test123"),
        full_name="测试医生",
        role=UserRole.DOCTOR,
        phone="13800000004",
        organization="测试反兴奋剂中心"
    )
    users.append(doctor)
    
    committee = User(
        username="test_committee",
        email="committee@test.com",
        hashed_password=get_password_hash("test123"),
        full_name="测试纪律委员",
        role=UserRole.DISCIPLINE_COMMITTEE,
        phone="13800000005",
        organization="测试纪律委员会"
    )
    users.append(committee)
    
    organizer = User(
        username="test_organizer",
        email="organizer@test.com",
        hashed_password=get_password_hash("test123"),
        full_name="测试组织者",
        role=UserRole.ORGANIZER,
        phone="13800000006",
        organization="测试组委会"
    )
    users.append(organizer)
    
    for user in users:
        db_session.add(user)
    
    db_session.commit()
    for user in users:
        db_session.refresh(user)
    
    return {
        "admin": admin,
        "coach": coach,
        "referee": referee,
        "doctor": doctor,
        "committee": committee,
        "organizer": organizer
    }


@pytest.fixture(scope="function")
def auth_headers(client, test_users):
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "test_admin",
            "password": "test123"
        }
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def test_athletes(db_session, test_users):
    athletes = []
    
    athlete1 = Athlete(
        name="测试运动员1",
        gender=Gender.MALE,
        birth_date=datetime(1995, 1, 1),
        nationality="中国",
        id_card="110101199501010001",
        team="测试队1",
        coach_id=test_users["coach"].id,
        height=1.80,
        weight=70.0
    )
    athletes.append(athlete1)
    
    athlete2 = Athlete(
        name="测试运动员2",
        gender=Gender.MALE,
        birth_date=datetime(1996, 2, 2),
        nationality="中国",
        id_card="110101199602020002",
        team="测试队2",
        coach_id=test_users["coach"].id,
        height=1.85,
        weight=75.0
    )
    athletes.append(athlete2)
    
    athlete3 = Athlete(
        name="测试运动员3",
        gender=Gender.FEMALE,
        birth_date=datetime(1997, 3, 3),
        nationality="中国",
        id_card="110101199703030003",
        team="测试队3",
        coach_id=test_users["coach"].id,
        height=1.70,
        weight=55.0
    )
    athletes.append(athlete3)
    
    for athlete in athletes:
        db_session.add(athlete)
    
    db_session.commit()
    for athlete in athletes:
        db_session.refresh(athlete)
    
    history1 = AthleteHistory(
        athlete_id=athletes[0].id,
        event_name="2025测试锦标赛",
        event_date=datetime(2025, 6, 1),
        category="田径短跑",
        result=10.20,
        result_unit="秒",
        rank=1,
        is_pb=True,
        is_sb=True,
        location="北京"
    )
    
    history2 = AthleteHistory(
        athlete_id=athletes[1].id,
        event_name="2025测试锦标赛",
        event_date=datetime(2025, 6, 1),
        category="田径短跑",
        result=10.30,
        result_unit="秒",
        rank=2,
        is_pb=True,
        is_sb=True,
        location="北京"
    )
    
    history3 = AthleteHistory(
        athlete_id=athletes[2].id,
        event_name="2025测试锦标赛",
        event_date=datetime(2025, 6, 2),
        category="田径短跑",
        result=11.50,
        result_unit="秒",
        rank=1,
        is_pb=True,
        is_sb=True,
        location="北京"
    )
    
    db_session.add_all([history1, history2, history3])
    db_session.commit()
    
    return athletes


@pytest.fixture(scope="function")
def test_venues(db_session):
    venues = []
    
    venue1 = Venue(
        name="测试体育场",
        location="北京市朝阳区",
        capacity=50000,
        sport_types="田径短跑,跳远,跳高",
        has_timing_system=True
    )
    venues.append(venue1)
    
    venue2 = Venue(
        name="测试体育馆",
        location="北京市海淀区",
        capacity=10000,
        sport_types="游泳,跳水",
        has_timing_system=True
    )
    venues.append(venue2)
    
    for venue in venues:
        db_session.add(venue)
    
    db_session.commit()
    for venue in venues:
        db_session.refresh(venue)
    
    return venues


@pytest.fixture(scope="function")
def test_events(db_session, test_users, test_venues):
    events = []
    
    event1 = Event(
        name="2026测试田径锦标赛",
        description="测试赛事",
        start_date=datetime(2026, 7, 15, 9, 0, 0),
        end_date=datetime(2026, 7, 20, 18, 0, 0),
        location="测试体育场",
        status=EventStatus.REGISTRATION_OPEN,
        max_participants=100,
        qualification_rules="达到国家一级运动员标准",
        advancement_rules="预赛取前8名进入决赛",
        created_by=test_users["organizer"].id
    )
    events.append(event1)
    
    db_session.add_all(events)
    db_session.commit()
    for event in events:
        db_session.refresh(event)
    
    categories = []
    category1 = EventCategory(
        event_id=event1.id,
        name="男子100米",
        sport_type="田径短跑",
        gender="male",
        min_qualification_result=10.50,
        result_unit="秒",
        estimated_duration=120,
        max_participants=32,
        rounds=2
    )
    categories.append(category1)
    
    category2 = EventCategory(
        event_id=event1.id,
        name="女子100米",
        sport_type="田径短跑",
        gender="female",
        min_qualification_result=11.80,
        result_unit="秒",
        estimated_duration=120,
        max_participants=32,
        rounds=2
    )
    categories.append(category2)
    
    category3 = EventCategory(
        event_id=event1.id,
        name="男子跳远",
        sport_type="跳远",
        gender="male",
        min_qualification_result=7.50,
        result_unit="米",
        estimated_duration=90,
        max_participants=24,
        rounds=2
    )
    categories.append(category3)
    
    db_session.add_all(categories)
    db_session.commit()
    for category in categories:
        db_session.refresh(category)
    
    return {
        "events": events,
        "categories": categories
    }


@pytest.fixture(scope="function")
def test_schedules(db_session, test_events, test_venues):
    event = test_events["events"][0]
    categories = test_events["categories"]
    venue = test_venues[0]
    
    schedules = []
    
    schedule1 = Schedule(
        event_id=event.id,
        category_id=categories[0].id,
        venue_id=venue.id,
        round_number=1,
        group_name="预赛",
        start_time=datetime(2026, 7, 16, 9, 0, 0),
        end_time=datetime(2026, 7, 16, 11, 0, 0),
        status=ScheduleStatus.CONFIRMED,
        has_conflicts=False
    )
    schedules.append(schedule1)
    
    schedule2 = Schedule(
        event_id=event.id,
        category_id=categories[0].id,
        venue_id=venue.id,
        round_number=2,
        group_name="决赛",
        start_time=datetime(2026, 7, 18, 19, 0, 0),
        end_time=datetime(2026, 7, 18, 21, 0, 0),
        status=ScheduleStatus.PROPOSED,
        has_conflicts=False
    )
    schedules.append(schedule2)
    
    db_session.add_all(schedules)
    db_session.commit()
    for schedule in schedules:
        db_session.refresh(schedule)
    
    return schedules


@pytest.fixture(scope="function")
def test_venue_resources(db_session, test_venues):
    venue = test_venues[0]
    
    resources = []
    
    resource1 = VenueResource(
        venue_id=venue.id,
        name="电子计时系统",
        resource_type=ResourceType.EQUIPMENT,
        description="高精度电子计时设备",
        quantity=2,
        available_quantity=2
    )
    resources.append(resource1)
    
    resource2 = VenueResource(
        venue_id=venue.id,
        name="医疗急救站",
        resource_type=ResourceType.MEDICAL,
        description="现场医疗急救设备和人员",
        quantity=1,
        available_quantity=1
    )
    resources.append(resource2)
    
    resource3 = VenueResource(
        venue_id=venue.id,
        name="安保人员",
        resource_type=ResourceType.SECURITY,
        description="现场安保人员",
        quantity=10,
        available_quantity=10
    )
    resources.append(resource3)
    
    for resource in resources:
        db_session.add(resource)
    
    db_session.commit()
    for resource in resources:
        db_session.refresh(resource)
    
    return resources
