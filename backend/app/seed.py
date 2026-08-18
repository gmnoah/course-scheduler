"""建表 + 演示数据（第一次运行执行：python -m app.seed）"""
from datetime import date, time

from app.core.database import Base, SessionLocal, engine
from app.models import (
    Class, Classroom, Course, CourseClass, CourseTeacher,
    DayPeriodDef, GlobalBlackout, Semester, SysUser, Teacher,
    TeacherPreference, WeekBlackout,
)
from app.api.auth import hash_password


def init_db():
    Base.metadata.create_all(bind=engine)


def seed_demo():
    db = SessionLocal()
    try:
        # 用户
        if not db.query(SysUser).filter(SysUser.username == "admin").first():
            db.add(SysUser(username="admin", password_hash=hash_password("admin123"),
                           role="admin"))
        db.commit()

        # 学期
        sem = Semester(name="2025-2026-1", start_date=date(2025, 9, 1),
                       end_date=date(2026, 1, 15), total_weeks=18)
        db.add(sem)
        db.flush()

        # 节次时段（上午1-4、下午5-8、晚上9-12）
        periods = [
            (1, time(8, 0), time(8, 45), "MORNING"),
            (2, time(8, 55), time(9, 40), "MORNING"),
            (3, time(10, 0), time(10, 45), "MORNING"),
            (4, time(10, 55), time(11, 40), "MORNING"),
            (5, time(14, 0), time(14, 45), "AFTERNOON"),
            (6, time(14, 55), time(15, 40), "AFTERNOON"),
            (7, time(16, 0), time(16, 45), "AFTERNOON"),
            (8, time(16, 55), time(17, 40), "AFTERNOON"),
            (9, time(19, 0), time(19, 45), "EVENING"),
            (10, time(19, 55), time(20, 40), "EVENING"),
            (11, time(20, 50), time(21, 35), "EVENING"),
            (12, time(21, 45), time(22, 30), "EVENING"),
        ]
        for no, st, et, sec in periods:
            db.add(DayPeriodDef(semester_id=sem.id, period_no=no,
                                start_time=st, end_time=et, section=sec))

        # 教师
        teachers = [
            Teacher(name="张老师", emp_no="T001", department="计算机系",
                    title="副教授", user_account="zhang"),
            Teacher(name="李老师", emp_no="T002", department="数学系",
                    title="教授", user_account="li"),
            Teacher(name="王老师", emp_no="T003", department="计算机系",
                    title="讲师", user_account="wang"),
            Teacher(name="赵老师", emp_no="T004", department="外语系",
                    title="副教授", user_account="zhao"),
            Teacher(name="孙老师", emp_no="T005", department="计算机系",
                    title="教授", user_account="sun"),
        ]
        db.add_all(teachers)
        db.flush()

        # 班级
        classes = [
            Class(name="软件2101", major="软件工程", grade="2021", student_count=45),
            Class(name="软件2102", major="软件工程", grade="2021", student_count=44),
            Class(name="计科2101", major="计算机科学", grade="2021", student_count=48),
            Class(name="计科2102", major="计算机科学", grade="2021", student_count=47),
        ]
        db.add_all(classes)
        db.flush()

        # 教室
        rooms = [
            Classroom(name="教3-101", building="教学楼3", capacity=240,
                      room_type="MULTIMEDIA"),
            Classroom(name="教3-201", building="教学楼3", capacity=120,
                      room_type="MULTIMEDIA"),
            Classroom(name="教3-305", building="教学楼3", capacity=80,
                      room_type="MULTIMEDIA"),
            Classroom(name="教1-102", building="教学楼1", capacity=60,
                      room_type="NORMAL"),
            Classroom(name="机房B302", building="实验楼B", capacity=50,
                      room_type="COMPUTER"),
            Classroom(name="机房B305", building="实验楼B", capacity=50,
                      room_type="COMPUTER"),
            Classroom(name="实验室A201", building="实验楼A", capacity=30,
                      room_type="LAB"),
            Classroom(name="体育馆", building="体育馆", capacity=200,
                      room_type="GYM"),
        ]
        db.add_all(rooms)
        db.flush()

        # 课程（涵盖不同学时/连排/周模式）
        courses = [
            # (course_no, name, credit, total_hours, weekly_hours, block_len,
            #  week_mode, week_start, week_end, room_type_req, [class_ids], [teacher_ids])
            ("MATH101", "高等数学", 4, 64, 4, 2, "RANGE", 1, 16, "MULTIMEDIA",
             [1, 2], [1]),
            ("CS201", "数据结构", 4, 64, 4, 2, "RANGE", 1, 16, "MULTIMEDIA",
             [1], [2]),
            ("CS202", "数据结构实验", 1, 32, 2, 4, "ODD", 1, 15, "COMPUTER",
             [1], [3]),
            ("EN101", "大学英语(上)", 2, 32, 2, 2, "RANGE", 1, 16, "MULTIMEDIA",
             [1, 2], [4]),
            ("EN102", "大学英语(下)", 2, 32, 2, 2, "RANGE", 1, 16, "MULTIMEDIA",
             [3, 4], [4]),
            ("CS301", "操作系统", 3.5, 56, 4, 2, "RANGE", 1, 14, "MULTIMEDIA",
             [1, 2], [5]),
            ("PE101", "体育", 1, 32, 2, 2, "RANGE", 1, 16, "GYM",
             [1, 2, 3, 4], [1]),
            ("CS401", "数据库原理", 3, 48, 4, 2, "RANGE", 1, 12, "MULTIMEDIA",
             [3, 4], [2]),
            ("CS402", "数据库课程设计", 2, 32, 2, 4, "LIST", None, None,
             "COMPUTER", [3], [3]),
        ]
        course_objs = []
        for (no, name, credit, th, wh, bl, wm, ws, we, rtr, cids, tids) in courses:
            week_list = [1, 2, 4, 6, 8, 10, 12, 14] if wm == "LIST" else None
            total_size = sum(db.get(Class, cid).student_count for cid in cids)
            c = Course(
                semester_id=sem.id, course_no=no, name=name, credit=credit,
                total_hours=th, weekly_hours=wh,
                class_count=max(1, round(wh / bl)),
                class_size=total_size, room_type_req=rtr, block_len=bl,
                week_mode=wm, week_start=ws, week_end=we, week_list=week_list,
            )
            db.add(c)
            db.flush()
            for cid in cids:
                db.add(CourseClass(course_id=c.id, class_id=cid))
            for tid in tids:
                db.add(CourseTeacher(course_id=c.id, teacher_id=tid))
            course_objs.append(c)

        # 规则：全局禁排（周三下午 5-8 节）+ 周禁排（第18周考试周 + 第9周运动会周五）
        db.add(GlobalBlackout(semester_id=sem.id, name="周三下午教研活动",
                              day_of_week=3, period_start=5, period_end=8))
        db.add(WeekBlackout(semester_id=sem.id, name="考试周停课",
                            week_start=18, week_end=18))
        db.add(WeekBlackout(semester_id=sem.id, name="运动会周周五停课",
                            week_start=9, week_end=9, day_of_week=5))

        # 教师偏好
        prefs = [
            # 张老师：周一1-2节硬禁排（系务会）；下午软不喜
            TeacherPreference(teacher_id=teachers[0].id, semester_id=sem.id,
                              level="L1", day_of_week=1, period_start=1,
                              period_end=2, remark="系务会"),
            TeacherPreference(teacher_id=teachers[0].id, semester_id=sem.id,
                              level="L2", day_of_week=None, period_start=5,
                              period_end=8, remark="下午尽量不排"),
            # 李老师：倾向上午3-4节
            TeacherPreference(teacher_id=teachers[1].id, semester_id=sem.id,
                              level="L3", day_of_week=None, period_start=3,
                              period_end=4),
            # 王老师：周五下午软不喜；每日上限4节
            TeacherPreference(teacher_id=teachers[2].id, semester_id=sem.id,
                              level="L2", day_of_week=5, period_start=5,
                              period_end=8),
            TeacherPreference(teacher_id=teachers[2].id, semester_id=sem.id,
                              level="L4", daily_limit=4),
        ]
        db.add_all(prefs)

        db.commit()
        print("演示数据初始化完成！")
        print("管理员账号: admin / admin123")
        print(f"学期: {sem.name}，共 {sem.total_weeks} 周")
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    seed_demo()
