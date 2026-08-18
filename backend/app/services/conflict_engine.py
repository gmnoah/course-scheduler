"""冲突检测引擎：C1~C10 硬冲突 + 软扣分（对应方案 docs/02 §6）"""
from sqlalchemy.orm import Session

from app.models import Classroom, Course, ScheduleItem
from app.services.rules_engine import RuleSet, expand_weeks


class Conflict:
    def __init__(self, code: str, message: str, severity: str = "HARD",
                 item_id: int | None = None, course_id: int | None = None):
        self.code = code
        self.message = message
        self.severity = severity
        self.item_id = item_id
        self.course_id = course_id

    def to_dict(self):
        return {
            "code": self.code,
            "message": self.message,
            "severity": self.severity,
            "item_id": self.item_id,
            "course_id": self.course_id,
        }


def course_weeks(course: Course, total_weeks: int) -> set[int]:
    """课程实际计划上课周（未扣禁排）"""
    return expand_weeks(course.week_mode, course.week_start, course.week_end,
                        course.week_list, total_weeks)


def check_item(db: Session, item: ScheduleItem, total_weeks: int,
               rs: RuleSet) -> list[Conflict]:
    """检查单个排课条目（不含与其他条目的互斥冲突）"""
    conflicts: list[Conflict] = []
    course = db.get(Course, item.course_id)
    if course is None:
        return [Conflict("C0", "课程不存在", "HARD", item_id=item.id)]

    # C6: 禁排时段（全局禁排、周禁排、教师硬禁排）
    for w in item.weeks:
        for p in range(item.period_start, item.period_end + 1):
            reason = rs.is_blocked_for_course(course, w, item.day_of_week, p)
            if reason:
                conflicts.append(Conflict(
                    "C6", f"第{w}周 星期{item.day_of_week} 第{p}节 落入{reason}", "HARD",
                    item_id=item.id, course_id=course.id,
                ))
                break

    # C9: 连排合法性
    block_len = item.period_end - item.period_start + 1
    if block_len != course.block_len:
        conflicts.append(Conflict(
            "C9", f"连排节数 {block_len} ≠ 课程要求 {course.block_len}", "HARD",
            item_id=item.id, course_id=course.id,
        ))

    return conflicts


def check_plan(db: Session, items: list[ScheduleItem], total_weeks: int,
               rs: RuleSet) -> tuple[list[Conflict], int, int]:
    """全量冲突检查：互斥冲突 + 资源冲突 + 规则冲突。
    返回 (冲突列表, 硬冲突数, 软扣分)
    """
    conflicts: list[Conflict] = []
    courses = {i.course_id: db.get(Course, i.course_id) for i in items}
    soft_score = 0

    # 构建索引
    by_teacher: dict[int, list[ScheduleItem]] = {}
    by_class: dict[int, list[ScheduleItem]] = {}
    by_room: dict[int, list[ScheduleItem]] = {}
    for item in items:
        course = courses.get(item.course_id)
        if course is None:
            continue
        # 教师索引
        for t in course.teachers:
            by_teacher.setdefault(t.id, []).append(item)
        # 班级索引（合班课对每个班都占）
        for c in course.classes:
            by_class.setdefault(c.id, []).append(item)
        # 教室索引
        if item.classroom_id:
            by_room.setdefault(item.classroom_id, []).append(item)

    def overlap(a: ScheduleItem, b: ScheduleItem) -> bool:
        if a.day_of_week != b.day_of_week:
            return False
        if not (set(a.weeks or []) & set(b.weeks or [])):
            return False
        return not (a.period_end < b.period_start or b.period_end < a.period_start)

    # C1 教师冲突
    for tid, items_list in by_teacher.items():
        for i in range(len(items_list)):
            for j in range(i + 1, len(items_list)):
                if overlap(items_list[i], items_list[j]):
                    c1_name = courses.get(items_list[i].course_id).name if courses.get(items_list[i].course_id) else f"课程#{items_list[i].course_id}"
                    c2_name = courses.get(items_list[j].course_id).name if courses.get(items_list[j].course_id) else f"课程#{items_list[j].course_id}"
                    conflicts.append(Conflict(
                        "C1", f"教师冲突:「{c1_name}」与「{c2_name}」在星期{items_list[i].day_of_week}时间重叠",
                        item_id=items_list[i].id, course_id=items_list[i].course_id,
                    ))

    # C2 班级冲突
    for cid, items_list in by_class.items():
        for i in range(len(items_list)):
            for j in range(i + 1, len(items_list)):
                if overlap(items_list[i], items_list[j]):
                    c1_name = courses.get(items_list[i].course_id).name if courses.get(items_list[i].course_id) else f"课程#{items_list[i].course_id}"
                    c2_name = courses.get(items_list[j].course_id).name if courses.get(items_list[j].course_id) else f"课程#{items_list[j].course_id}"
                    conflicts.append(Conflict(
                        "C2", f"班级冲突:「{c1_name}」与「{c2_name}」在星期{items_list[i].day_of_week}时间重叠",
                        item_id=items_list[i].id, course_id=items_list[i].course_id,
                    ))

    # C3 教室冲突
    for rid, items_list in by_room.items():
        for i in range(len(items_list)):
            for j in range(i + 1, len(items_list)):
                if overlap(items_list[i], items_list[j]):
                    c1_name = courses.get(items_list[i].course_id).name if courses.get(items_list[i].course_id) else f"课程#{items_list[i].course_id}"
                    c2_name = courses.get(items_list[j].course_id).name if courses.get(items_list[j].course_id) else f"课程#{items_list[j].course_id}"
                    conflicts.append(Conflict(
                        "C3", f"教室冲突: 教室#{rid} 在星期{items_list[i].day_of_week}被「{c1_name}」与「{c2_name}」重复占用",
                        item_id=items_list[i].id, course_id=items_list[i].course_id,
                    ))

    # C4/C5 教室容量/类型 + 规则冲突 + 软扣分
    for item in items:
        course = courses.get(item.course_id)
        if not course:
            continue
        room = db.get(Classroom, item.classroom_id) if item.classroom_id else None
        if room is not None:
            if course.class_size and course.class_size > room.capacity:
                conflicts.append(Conflict(
                    "C4", f"课程「{course.name}」人数({course.class_size}) > 教室容量({room.capacity})",
                    item_id=item.id, course_id=course.id,
                ))
            if course.room_type_req and room.room_type != course.room_type_req:
                conflicts.append(Conflict(
                    "C5", f"课程「{course.name}」需要{course.room_type_req}教室，当前教室为{room.room_type}",
                    item_id=item.id, course_id=course.id,
                ))
        # 规则禁排
        for w in (item.weeks or []):
            for p in range(item.period_start, item.period_end + 1):
                reason = rs.is_blocked_for_course(course, w, item.day_of_week, p)
                if reason:
                    conflicts.append(Conflict(
                        "C6", f"课程「{course.name}」在第{w}周 星期{item.day_of_week} 第{p}节 落入{reason}",
                        item_id=item.id, course_id=course.id,
                    ))
                    break

        # 软扣分计算（惩罚+，奖励-）
        for w in (item.weeks or []):
            for p in range(item.period_start, item.period_end + 1):
                soft_score += rs.get_course_soft_score(course, w, item.day_of_week, p)

    hard = sum(1 for c in conflicts if c.severity == "HARD")
    return conflicts, hard, soft_score
