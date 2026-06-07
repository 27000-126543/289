from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models.user import User, UserRole
from app.models.athlete import Athlete, AthleteHistory, Gender
from app.models.event import Event, EventCategory, Venue, EventStatus
import hashlib

def get_password_hash_simple(password: str) -> str:
    hash_obj = hashlib.sha256(password.encode())
    return f"$2b$12$" + hash_obj.hexdigest()[:53]


def seed_database():
    db = SessionLocal()
    try:
        print("开始初始化测试数据...")

        if db.query(User).count() > 0:
            print("数据库已有数据，跳过初始化")
            return

        admin = User(
            username="admin",
            email="admin@sports.com",
            hashed_password=get_password_hash_simple("admin123"),
            full_name="系统管理员",
            role=UserRole.ADMIN,
            phone="13800000001",
            organization="赛事组委会"
        )

        coach = User(
            username="coach01",
            email="coach01@sports.com",
            hashed_password=get_password_hash_simple("coach123"),
            full_name="张教练",
            role=UserRole.COACH,
            phone="13800000002",
            organization="国家队"
        )

        referee = User(
            username="referee01",
            email="referee01@sports.com",
            hashed_password=get_password_hash_simple("referee123"),
            full_name="李裁判",
            role=UserRole.REFEREE,
            phone="13800000003",
            organization="裁判委员会"
        )

        doctor = User(
            username="doctor01",
            email="doctor01@sports.com",
            hashed_password=get_password_hash_simple("doctor123"),
            full_name="王医生",
            role=UserRole.DOCTOR,
            phone="13800000004",
            organization="反兴奋剂中心"
        )

        committee = User(
            username="committee01",
            email="committee01@sports.com",
            hashed_password=get_password_hash_simple("committee123"),
            full_name="纪律委员会成员",
            role=UserRole.DISCIPLINE_COMMITTEE,
            phone="13800000005",
            organization="纪律委员会"
        )

        organizer = User(
            username="organizer01",
            email="organizer01@sports.com",
            hashed_password=get_password_hash_simple("organizer123"),
            full_name="赛事组织者",
            role=UserRole.ORGANIZER,
            phone="13800000006",
            organization="赛事组委会"
        )

        db.add_all([admin, coach, referee, doctor, committee, organizer])
        db.commit()
        print("用户数据创建完成")

        venue1 = Venue(
            name="国家体育场",
            location="北京市朝阳区",
            capacity=80000,
            sport_types="田径短跑,田径长跑,跳远,跳高",
            has_timing_system=True
        )

        venue2 = Venue(
            name="国家游泳中心",
            location="北京市海淀区",
            capacity=17000,
            sport_types="游泳,跳水",
            has_timing_system=True
        )

        db.add_all([venue1, venue2])
        db.commit()
        print("场馆数据创建完成")

        event = Event(
            name="2026年全国田径锦标赛",
            description="全国最高水平田径赛事，包含多个田径项目",
            start_date=datetime(2026, 7, 15, 9, 0, 0),
            end_date=datetime(2026, 7, 20, 18, 0, 0),
            location="国家体育场",
            status=EventStatus.REGISTRATION_OPEN,
            max_participants=500,
            qualification_rules="各项目达到国家一级运动员标准",
            advancement_rules="预赛取前8名进入决赛",
            created_by=organizer.id
        )
        db.add(event)
        db.commit()

        category1 = EventCategory(
            event_id=event.id,
            name="男子100米",
            sport_type="田径短跑",
            gender="male",
            min_qualification_result=10.50,
            result_unit="秒",
            estimated_duration=120,
            max_participants=32,
            rounds=2
        )

        category2 = EventCategory(
            event_id=event.id,
            name="女子100米",
            sport_type="田径短跑",
            gender="female",
            min_qualification_result=11.80,
            result_unit="秒",
            estimated_duration=120,
            max_participants=32,
            rounds=2
        )

        category3 = EventCategory(
            event_id=event.id,
            name="男子跳远",
            sport_type="跳远",
            gender="male",
            min_qualification_result=7.50,
            result_unit="米",
            estimated_duration=90,
            max_participants=24,
            rounds=2
        )

        db.add_all([category1, category2, category3])
        db.commit()
        print("赛事和项目数据创建完成")

        athlete1 = Athlete(
            user_id=None,
            name="苏炳天",
            gender=Gender.MALE,
            birth_date=datetime(1995, 8, 20),
            nationality="中国",
            id_card="110101199508200001",
            team="广东队",
            coach_id=coach.id,
            height=1.72,
            weight=65.0
        )

        athlete2 = Athlete(
            user_id=None,
            name="谢震业",
            gender=Gender.MALE,
            birth_date=datetime(1993, 8, 17),
            nationality="中国",
            id_card="330102199308170002",
            team="浙江队",
            coach_id=coach.id,
            height=1.83,
            weight=73.0
        )

        athlete3 = Athlete(
            user_id=None,
            name="葛曼棋",
            gender=Gender.FEMALE,
            birth_date=datetime(1997, 10, 13),
            nationality="中国",
            id_card="350102199710130003",
            team="福建队",
            coach_id=coach.id,
            height=1.63,
            weight=52.0
        )

        athlete4 = Athlete(
            user_id=None,
            name="王嘉男",
            gender=Gender.MALE,
            birth_date=datetime(1996, 8, 27),
            nationality="中国",
            id_card="320102199608270004",
            team="江苏队",
            coach_id=coach.id,
            height=1.85,
            weight=75.0
        )

        athlete5 = Athlete(
            user_id=None,
            name="韦永丽",
            gender=Gender.FEMALE,
            birth_date=datetime(1991, 10, 11),
            nationality="中国",
            id_card="450102199110110005",
            team="广西队",
            coach_id=coach.id,
            height=1.68,
            weight=55.0
        )

        db.add_all([athlete1, athlete2, athlete3, athlete4, athlete5])
        db.commit()
        print("运动员数据创建完成")

        history1_1 = AthleteHistory(
            athlete_id=athlete1.id,
            event_name="2025年世界田径锦标赛",
            event_date=datetime(2025, 8, 20),
            category="田径短跑",
            result=9.98,
            result_unit="秒",
            rank=3,
            is_pb=True,
            is_sb=True,
            location="匈牙利布达佩斯",
            notes="创造个人最好成绩"
        )

        history1_2 = AthleteHistory(
            athlete_id=athlete1.id,
            event_name="2025年全国田径冠军赛",
            event_date=datetime(2025, 6, 15),
            category="田径短跑",
            result=10.05,
            result_unit="秒",
            rank=1,
            location="杭州"
        )

        history2_1 = AthleteHistory(
            athlete_id=athlete2.id,
            event_name="2025年世界田径锦标赛",
            event_date=datetime(2025, 8, 20),
            category="田径短跑",
            result=10.02,
            result_unit="秒",
            rank=4,
            is_pb=True,
            is_sb=True,
            location="匈牙利布达佩斯"
        )

        history3_1 = AthleteHistory(
            athlete_id=athlete3.id,
            event_name="2025年全国田径冠军赛",
            event_date=datetime(2025, 6, 16),
            category="田径短跑",
            result=11.15,
            result_unit="秒",
            rank=1,
            is_pb=True,
            is_sb=True,
            location="杭州"
        )

        history4_1 = AthleteHistory(
            athlete_id=athlete4.id,
            event_name="2025年世界田径锦标赛",
            event_date=datetime(2025, 8, 24),
            category="跳远",
            result=8.36,
            result_unit="米",
            rank=2,
            is_pb=True,
            is_sb=True,
            location="匈牙利布达佩斯"
        )

        history5_1 = AthleteHistory(
            athlete_id=athlete5.id,
            event_name="2025年全国田径冠军赛",
            event_date=datetime(2025, 6, 16),
            category="田径短跑",
            result=11.23,
            result_unit="秒",
            rank=2,
            location="杭州"
        )

        db.add_all([history1_1, history1_2, history2_1, history3_1, history4_1, history5_1])
        db.commit()
        print("运动员历史成绩数据创建完成")

        print("测试数据初始化完成！")
        print("默认账号：")
        print("  管理员: admin / admin123")
        print("  教练: coach01 / coach123")
        print("  裁判: referee01 / referee123")
        print("  医生: doctor01 / doctor123")
        print("  纪律委员会: committee01 / committee123")
        print("  组织者: organizer01 / organizer123")

    except Exception as e:
        print(f"初始化数据失败: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
