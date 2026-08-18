"""规则引擎：将数据库中的规则转换为算法使用的 禁排/惩罚/奖励 映射表"""
from typing import Optional

from sqlalchemy.orm import Session

from app.models import (
    Course, GlobalBlackout, TeacherPreference, WeekBlackout,
)

# 星期编号：1=周一 ... 7=周日
DAYS = [1, 2, 3, 4, 5, 6, 7]


def expand_weeks(week_mode: str, week_start: Optional[int], week_end: Optional[int],
                 week_list: Optional[list[int]], total_weeks: int) -> set[int]:
    """将周模式展开为具体周号集合"""
    if week_mode == "ALL":
        return set(range(1, total_weeks + 1))
    if week_mode == "RANGE":
        s, e = week_start or 1, week_end or total_weeks
        return set(range(s, e + 1))
    if week_mode == "ODD":
        s, e = week_start or 1, week_end or total_weeks
        return {w for w in range(s, e + 1) if w % 2 == 1}
    if week_mode == "EVEN":
        s, e = week_start or 1, week_end or total_weeks
        return {w for w in range(s, e + 1) if w % 2 == 0}
    if week_mode == "LIST":
        return set(week_list or [])
    return set(range(1, total_weeks + 1))


def _scope_matches(scope: str, scope_ids: Optional[list[int]],
                   course: Course) -> bool:
    """判断一条规则是否作用于该课程"""
    if scope == "ALL" or not scope_ids:
        return True
    if scope == "COURSE":
        return course.id in scope_ids
    if scope == "CLASS":
        return any(c.id in scope_ids for c in course.classes)
    if scope == "TEACHER":
        return any(t.id in scope_ids for t in course.teachers)
    return True


class RuleSet:
    """一次排课运行所需的全部规则快照"""

    def __init__(self, semester_id: int, total_weeks: int):
        self.semester_id = semester_id
        self.total_weeks = total_weeks
        self.blocked: dict[tuple[int, int, int], str] = {}  # (week, day, period) -> 原因
        self.penalty: dict[tuple[int, int, int], int] = {}  # (week, day, period) -> 全局惩罚
        self.bonus: dict[tuple[int, int, int], int] = {}    # (week, day, period) -> 全局奖励
        self.teacher_blocked: dict[int, dict[tuple[int, int, int], str]] = {}  # teacher_id -> {(w,d,p): reason}
        self.teacher_penalty: dict[int, dict[tuple[int, int, int], int]] = {}
        self.teacher_bonus: dict[int, dict[tuple[int, int, int], int]] = {}
        self.teacher_daily_limit: dict[int, int] = {}
        self.daily_limits_hard: set[int] = set()

    def add_blocked(self, week: int, day: int, period: int, reason: str):
        self.blocked[(week, day, period)] = reason

    def add_penalty(self, week: int, day: int, period: int, score: int):
        self.penalty[(week, day, period)] = self.penalty.get((week, day, period), 0) + score

    def add_bonus(self, week: int, day: int, period: int, score: int):
        self.bonus[(week, day, period)] = self.bonus.get((week, day, period), 0) + score

    def is_blocked(self, week: int, day: int, period: int) -> bool:
        """全局禁排判断"""
        return (week, day, period) in self.blocked

    def is_blocked_for_course(self, course: Course, week: int, day: int, period: int) -> Optional[str]:
        """检查特定课程在该节次是否受全局或教师硬禁排限制"""
        key = (week, day, period)
        if key in self.blocked:
            return self.blocked[key]
        for t in getattr(course, "teachers", []):
            if t.id in self.teacher_blocked and key in self.teacher_blocked[t.id]:
                return self.teacher_blocked[t.id][key]
        return None

    def get_course_soft_score(self, course: Course, week: int, day: int, period: int) -> int:
        """计算软约束得分（惩罚为正，奖励为负）"""
        key = (week, day, period)
        score = self.penalty.get(key, 0) - self.bonus.get(key, 0)
        for t in getattr(course, "teachers", []):
            t_pen = self.teacher_penalty.get(t.id, {}).get(key, 0)
            t_bon = self.teacher_bonus.get(t.id, {}).get(key, 0)
            score += t_pen - t_bon
        return score


def build_ruleset(db: Session, semester_id: int, total_weeks: int,
                  course: Optional[Course] = None,
                  teacher_ids: Optional[set[int]] = None) -> RuleSet:
    """构建规则集"""
    rs = RuleSet(semester_id, total_weeks)

    # ---- 全局禁排 ----
    for gb in db.query(GlobalBlackout).filter(GlobalBlackout.semester_id == semester_id):
        if course is not None and not _scope_matches(gb.scope, gb.scope_ids, course):
            continue
        weeks = expand_weeks(gb.week_mode, gb.week_start, gb.week_end,
                             gb.week_list, total_weeks)
        for w in weeks:
            for p in range(gb.period_start, gb.period_end + 1):
                rs.add_blocked(w, gb.day_of_week, p, f"全局禁排:{gb.name}")

    # ---- 周禁排 ----
    for wb in db.query(WeekBlackout).filter(WeekBlackout.semester_id == semester_id):
        if course is not None and not _scope_matches(wb.scope, wb.scope_ids, course):
            continue
        weeks = set(range(wb.week_start, wb.week_end + 1))
        days = [wb.day_of_week] if wb.day_of_week else DAYS
        if wb.period_start is not None:
            periods = list(range(wb.period_start, (wb.period_end or wb.period_start) + 1))
        else:
            periods = None  # 全天
        for w in weeks:
            for d in days:
                if periods is None:
                    # 全天禁排：覆盖所有常用节次
                    for p in range(1, 20):
                        rs.add_blocked(w, d, p, f"周禁排:{wb.name}")
                else:
                    for p in periods:
                        rs.add_blocked(w, d, p, f"周禁排:{wb.name}")

    # ---- 教师偏好 ----
    prefs = db.query(TeacherPreference).filter(
        TeacherPreference.semester_id == semester_id
    )
    if teacher_ids is not None:
        prefs = prefs.filter(TeacherPreference.teacher_id.in_(teacher_ids))
    for pref in prefs:
        weeks = expand_weeks(pref.week_mode, pref.week_start, pref.week_end,
                             pref.week_list, total_weeks)
        days = [pref.day_of_week] if pref.day_of_week else DAYS
        if pref.level == "L4":
            rs.teacher_daily_limit[pref.teacher_id] = pref.daily_limit or 0
            continue
        periods = list(range(pref.period_start or 1, (pref.period_end or pref.period_start or 1) + 1))
        for w in weeks:
            for d in days:
                for p in periods:
                    key = (w, d, p)
                    if pref.level == "L1":
                        rs.teacher_blocked.setdefault(pref.teacher_id, {})[key] = f"教师硬禁排 (教师#{pref.teacher_id})"
                    elif pref.level == "L2":
                        rs.teacher_penalty.setdefault(pref.teacher_id, {})[key] = 10
                    elif pref.level == "L3":
                        rs.teacher_bonus.setdefault(pref.teacher_id, {})[key] = 3
    return rs
