"""数据模型定义（对应方案 docs/04 数据库设计）"""
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Table,
    Text, UniqueConstraint, JSON, Time,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


# ---------- 学期与节次 ----------
class Semester(Base):
    __tablename__ = "semester"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    total_weeks = Column(Integer, nullable=False)
    status = Column(String(10), nullable=False, default="ACTIVE")
    created_at = Column(DateTime, default=datetime.utcnow)

    periods = relationship("DayPeriodDef", back_populates="semester",
                           cascade="all, delete-orphan")


class DayPeriodDef(Base):
    """节次时段定义：第几节、起止时间、所属时段(上午/下午/晚上)"""
    __tablename__ = "day_period_def"
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semester.id"), nullable=False)
    period_no = Column(Integer, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    section = Column(String(10), nullable=False)  # MORNING/AFTERNOON/EVENING

    semester = relationship("Semester", back_populates="periods")
    __table_args__ = (UniqueConstraint("semester_id", "period_no"),)


# ---------- 基础数据 ----------
class Teacher(Base):
    __tablename__ = "teacher"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    emp_no = Column(String(20), unique=True)
    department = Column(String(100))
    title = Column(String(30))
    email = Column(String(100))
    user_account = Column(String(50), unique=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    preferences = relationship("TeacherPreference", back_populates="teacher",
                               cascade="all, delete-orphan")


class Class(Base):
    __tablename__ = "class"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    major = Column(String(100))
    grade = Column(String(10))
    student_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class Classroom(Base):
    __tablename__ = "classroom"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    building = Column(String(50))
    capacity = Column(Integer, nullable=False)
    room_type = Column(String(20), nullable=False)  # NORMAL/MULTIMEDIA/COMPUTER/LAB/GYM
    campus = Column(String(50))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# 课程×班级（合班）
class CourseClass(Base):
    __tablename__ = "course_class"
    course_id = Column(Integer, ForeignKey("course.id"), primary_key=True)
    class_id = Column(Integer, ForeignKey("class.id"), primary_key=True)


# 课程×教师（主讲/辅导）
class CourseTeacher(Base):
    __tablename__ = "course_teacher"
    course_id = Column(Integer, ForeignKey("course.id"), primary_key=True)
    teacher_id = Column(Integer, ForeignKey("teacher.id"), primary_key=True)
    role = Column(String(10), nullable=False, default="MAIN")


class Course(Base):
    __tablename__ = "course"
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semester.id"), nullable=False)
    course_no = Column(String(20), nullable=False)
    name = Column(String(100), nullable=False)
    credit = Column(Numeric(3, 1), nullable=False, default=0)
    total_hours = Column(Integer, nullable=False)          # 计划总学时
    weekly_hours = Column(Integer, nullable=False)         # 周学时
    class_count = Column(Integer, nullable=False, default=1)  # 每周上课频次
    class_size = Column(Integer, nullable=False, default=0)   # 上课人数
    room_type_req = Column(String(20))                     # 教室类型要求
    block_len = Column(Integer, nullable=False, default=2) # 连排节数
    week_mode = Column(String(10), nullable=False, default="ALL")
    week_start = Column(Integer)
    week_end = Column(Integer)
    week_list = Column(JSON)
    remark = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)

    semester = relationship("Semester")
    classes = relationship("Class", secondary="course_class")
    teachers = relationship("Teacher", secondary="course_teacher")


# ---------- 规则 ----------
class GlobalBlackout(Base):
    """全局禁排：某(星期×节次×周)不可排课"""
    __tablename__ = "global_blackout"
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semester.id"), nullable=False)
    name = Column(String(100), nullable=False)
    day_of_week = Column(Integer, nullable=False)
    period_start = Column(Integer, nullable=False)
    period_end = Column(Integer, nullable=False)
    week_mode = Column(String(10), nullable=False, default="ALL")
    week_start = Column(Integer)
    week_end = Column(Integer)
    week_list = Column(JSON)
    scope = Column(String(10), nullable=False, default="ALL")  # ALL/COURSE/CLASS/TEACHER
    scope_ids = Column(JSON)
    created_by = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)


class WeekBlackout(Base):
    """周禁排：指定周(段)停课"""
    __tablename__ = "week_blackout"
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semester.id"), nullable=False)
    name = Column(String(100), nullable=False)
    week_start = Column(Integer, nullable=False)
    week_end = Column(Integer, nullable=False)
    day_of_week = Column(Integer)       # NULL=整周
    period_start = Column(Integer)      # NULL=全天
    period_end = Column(Integer)
    scope = Column(String(10), nullable=False, default="ALL")
    scope_ids = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class TeacherPreference(Base):
    """教师偏好：L1硬禁排 / L2软不喜 / L3倾向 / L4每日上限"""
    __tablename__ = "teacher_preference"
    id = Column(Integer, primary_key=True)
    teacher_id = Column(Integer, ForeignKey("teacher.id"), nullable=False)
    semester_id = Column(Integer, ForeignKey("semester.id"), nullable=False)
    level = Column(String(2), nullable=False)
    day_of_week = Column(Integer)       # 1-7；L4 时 NULL 表示每日
    period_start = Column(Integer)
    period_end = Column(Integer)
    week_mode = Column(String(10), nullable=False, default="ALL")
    week_start = Column(Integer)
    week_end = Column(Integer)
    week_list = Column(JSON)
    daily_limit = Column(Integer)       # 仅 L4
    remark = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)

    teacher = relationship("Teacher", back_populates="preferences")
    __table_args__ = (
        UniqueConstraint("teacher_id", "semester_id", "level", "day_of_week",
                         "period_start", "period_end", "week_mode"),
    )


# ---------- 排课方案与结果 ----------
class Plan(Base):
    __tablename__ = "plan"
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semester.id"), nullable=False)
    name = Column(String(100), nullable=False)
    status = Column(String(10), nullable=False, default="DRAFT")  # DRAFT/PUBLISHED/ARCHIVED
    score = Column(Integer, default=0)
    hard_conflicts = Column(Integer, nullable=False, default=0)
    soft_score = Column(Integer, nullable=False, default=0)
    unplaced = Column(Integer, nullable=False, default=0)
    created_by = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    items = relationship("ScheduleItem", back_populates="plan",
                         cascade="all, delete-orphan")


class ScheduleItem(Base):
    __tablename__ = "schedule_item"
    id = Column(Integer, primary_key=True)
    plan_id = Column(Integer, ForeignKey("plan.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("course.id"), nullable=False)
    classroom_id = Column(Integer, ForeignKey("classroom.id"), nullable=False)
    day_of_week = Column(Integer, nullable=False)
    period_start = Column(Integer, nullable=False)
    period_end = Column(Integer, nullable=False)
    weeks = Column(JSON, nullable=False)      # [1,2,3,...]
    teacher_id = Column(Integer)
    is_manual = Column(Boolean, nullable=False, default=False)
    updated_by = Column(Integer)
    updated_at = Column(DateTime, default=datetime.utcnow)

    plan = relationship("Plan", back_populates="items")
    course = relationship("Course")
    classroom = relationship("Classroom")


class ScheduleHistory(Base):
    __tablename__ = "schedule_history"
    id = Column(Integer, primary_key=True)
    plan_id = Column(Integer, ForeignKey("plan.id"), nullable=False)
    item_id = Column(Integer)
    action = Column(String(20), nullable=False)
    before_json = Column(JSON)
    after_json = Column(JSON)
    operator_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    operator_id = Column(Integer)
    action = Column(String(50), nullable=False)
    target_type = Column(String(50))
    target_id = Column(Integer)
    detail = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


# ---------- 用户 ----------
class SysUser(Base):
    __tablename__ = "sys_user"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)   # admin/teacher/viewer
    teacher_id = Column(Integer)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
