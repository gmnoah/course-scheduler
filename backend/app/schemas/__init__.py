"""Pydantic 模型：请求/响应数据结构"""
from datetime import date, datetime, time
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- 学期 ----------
class PeriodDefIn(BaseModel):
    period_no: int
    start_time: time
    end_time: time
    section: str = "MORNING"


class SemesterIn(BaseModel):
    name: str
    start_date: date
    end_date: date
    total_weeks: int
    periods: list[PeriodDefIn] = []


class SemesterOut(ORMModel):
    id: int
    name: str
    start_date: date
    end_date: date
    total_weeks: int
    status: str


class PeriodDefOut(ORMModel):
    id: int
    period_no: int
    start_time: time
    end_time: time
    section: str


class SemesterDetailOut(ORMModel):
    id: int
    name: str
    start_date: date
    end_date: date
    total_weeks: int
    status: str
    periods: list[PeriodDefOut] = []


# ---------- 基础数据 ----------
class TeacherIn(BaseModel):
    name: str
    emp_no: Optional[str] = None
    department: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    user_account: Optional[str] = None
    is_active: bool = True


class TeacherOut(ORMModel):
    id: int
    name: str
    emp_no: Optional[str] = None
    department: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    user_account: Optional[str] = None
    is_active: bool


class ClassIn(BaseModel):
    name: str
    major: Optional[str] = None
    grade: Optional[str] = None
    student_count: int = 0


class ClassOut(ORMModel):
    id: int
    name: str
    major: Optional[str] = None
    grade: Optional[str] = None
    student_count: int


class ClassroomIn(BaseModel):
    name: str
    building: Optional[str] = None
    capacity: int
    room_type: str = "NORMAL"
    campus: Optional[str] = None
    is_active: bool = True


class ClassroomOut(ORMModel):
    id: int
    name: str
    building: Optional[str] = None
    capacity: int
    room_type: str
    campus: Optional[str] = None
    is_active: bool


class CourseIn(BaseModel):
    semester_id: int
    course_no: str
    name: str
    credit: float = 0
    total_hours: int
    weekly_hours: int
    class_count: Optional[int] = None
    class_size: Optional[int] = None
    room_type_req: Optional[str] = None
    block_len: int = 2
    week_mode: str = "ALL"
    week_start: Optional[int] = None
    week_end: Optional[int] = None
    week_list: Optional[list[int]] = None
    class_ids: list[int] = []
    teacher_ids: list[int] = []
    remark: Optional[str] = None


class CourseOut(ORMModel):
    id: int
    semester_id: int
    course_no: str
    name: str
    credit: float
    total_hours: int
    weekly_hours: int
    class_count: int
    class_size: int
    room_type_req: Optional[str]
    block_len: int
    week_mode: str
    week_start: Optional[int]
    week_end: Optional[int]
    week_list: Optional[list[int]]
    remark: Optional[str]
    class_ids: list[int] = []
    teacher_ids: list[int] = []
    teacher_names: list[str] = []


# ---------- 规则 ----------
class GlobalBlackoutIn(BaseModel):
    semester_id: int
    name: str
    day_of_week: int
    period_start: int
    period_end: int
    week_mode: str = "ALL"
    week_start: Optional[int] = None
    week_end: Optional[int] = None
    week_list: Optional[list[int]] = None
    scope: str = "ALL"
    scope_ids: Optional[list[int]] = None


class GlobalBlackoutOut(ORMModel):
    id: int
    semester_id: int
    name: str
    day_of_week: int
    period_start: int
    period_end: int
    week_mode: str
    week_start: Optional[int]
    week_end: Optional[int]
    week_list: Optional[list[int]]
    scope: str
    scope_ids: Optional[list[int]]


class WeekBlackoutIn(BaseModel):
    semester_id: int
    name: str
    week_start: int
    week_end: int
    day_of_week: Optional[int] = None
    period_start: Optional[int] = None
    period_end: Optional[int] = None
    scope: str = "ALL"
    scope_ids: Optional[list[int]] = None


class WeekBlackoutOut(ORMModel):
    id: int
    semester_id: int
    name: str
    week_start: int
    week_end: int
    day_of_week: Optional[int]
    period_start: Optional[int]
    period_end: Optional[int]
    scope: str
    scope_ids: Optional[list[int]]


class PreferenceIn(BaseModel):
    teacher_id: int
    semester_id: int
    level: str  # L1/L2/L3/L4
    day_of_week: Optional[int] = None
    period_start: Optional[int] = None
    period_end: Optional[int] = None
    week_mode: str = "ALL"
    week_start: Optional[int] = None
    week_end: Optional[int] = None
    week_list: Optional[list[int]] = None
    daily_limit: Optional[int] = None
    remark: Optional[str] = None


class PreferenceOut(ORMModel):
    id: int
    teacher_id: int
    semester_id: int
    level: str
    day_of_week: Optional[int]
    period_start: Optional[int]
    period_end: Optional[int]
    week_mode: str
    week_start: Optional[int]
    week_end: Optional[int]
    week_list: Optional[list[int]]
    daily_limit: Optional[int]
    remark: Optional[str]
