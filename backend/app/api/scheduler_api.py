"""排课 API：自动排课、方案管理、课表查询、冲突检测、人工微调、拖拽槽位计算、日历导出与统计"""
from datetime import datetime, timedelta
import io
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import (
    Class, Classroom, Course, DayPeriodDef, Plan, ScheduleItem, Semester, Teacher,
)
from app.schemas import ORMModel
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["scheduler"])


class SchedulerRunIn(BaseModel):
    semester_id: int
    time_budget: float = 30.0
    seed: int = 42


class SchedulerRunOut(BaseModel):
    plan_id: int | None = None
    plan_name: str | None = None
    score: int | None = None
    hard_conflicts: int | None = None
    soft_score: int | None = None
    unplaced: int | None = None
    course_count: int | None = None
    conflicts: list[dict] = []
    unplaced_detail: list[dict] = []
    error: str | None = None


@router.post("/scheduler/run", response_model=SchedulerRunOut)
def run_scheduler(body: SchedulerRunIn, db: Session = Depends(get_db),
                  _=Depends(get_current_user)):
    from app.services.scheduler import schedule
    result = schedule(db, body.semester_id, _total_weeks(db, body.semester_id),
                      time_budget=body.time_budget, seed=body.seed)
    return result


def _total_weeks(db: Session, semester_id: int) -> int:
    sem = db.get(Semester, semester_id)
    return sem.total_weeks if sem else 18


# ---------- 方案管理 ----------
class PlanOut(ORMModel):
    id: int
    semester_id: int
    name: str
    status: str
    score: int | None = None
    hard_conflicts: int = 0
    soft_score: int = 0
    unplaced: int = 0
    created_at: object = None


@router.get("/plans", response_model=list[PlanOut])
def list_plans(semester_id: int | None = None,
               db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(Plan)
    if semester_id:
        q = q.filter(Plan.semester_id == semester_id)
    return q.order_by(Plan.id.desc()).all()


@router.get("/plans/{pid}", response_model=PlanOut)
def get_plan(pid: int, db: Session = Depends(get_db),
             _=Depends(get_current_user)):
    p = db.get(Plan, pid)
    if not p:
        raise HTTPException(404, "方案不存在")
    return p


@router.post("/plans/{pid}/publish", response_model=PlanOut)
def publish_plan(pid: int, db: Session = Depends(get_db),
                 _=Depends(get_current_user)):
    p = db.get(Plan, pid)
    if not p:
        raise HTTPException(404, "方案不存在")
    db.query(Plan).filter(Plan.semester_id == p.semester_id,
                          Plan.status == "PUBLISHED").update({"status": "ARCHIVED"})
    p.status = "PUBLISHED"
    db.commit()
    db.refresh(p)
    return p


@router.delete("/plans/{pid}", status_code=204)
def delete_plan(pid: int, db: Session = Depends(get_db),
                _=Depends(get_current_user)):
    p = db.get(Plan, pid)
    if not p:
        raise HTTPException(404, "方案不存在")
    db.delete(p)
    db.commit()


# ---------- 课表查询 ----------
class TimetableItem(BaseModel):
    id: int
    course_id: int
    course_name: str
    course_no: str | None = None
    block_len: int = 2
    class_size: int = 0
    teacher_ids: list[int] = []
    teacher_names: list[str] = []
    class_ids: list[int] = []
    class_names: list[str] = []
    classroom_id: int | None = None
    classroom_name: str | None = None
    classroom_capacity: int | None = None
    day_of_week: int
    period_start: int
    period_end: int
    weeks: list[int]


def _item_out(db: Session, it: ScheduleItem) -> TimetableItem:
    course = db.get(Course, it.course_id)
    room = db.get(Classroom, it.classroom_id) if it.classroom_id else None
    return TimetableItem(
        id=it.id,
        course_id=it.course_id,
        course_name=course.name if course else f"课程#{it.course_id}",
        course_no=course.course_no if course else None,
        block_len=course.block_len if course else (it.period_end - it.period_start + 1),
        class_size=course.class_size if course else 0,
        teacher_ids=[t.id for t in (course.teachers if course else [])],
        teacher_names=[t.name for t in (course.teachers if course else [])],
        class_ids=[c.id for c in (course.classes if course else [])],
        class_names=[c.name for c in (course.classes if course else [])],
        classroom_id=it.classroom_id,
        classroom_name=room.name if room else None,
        classroom_capacity=room.capacity if room else None,
        day_of_week=it.day_of_week,
        period_start=it.period_start,
        period_end=it.period_end,
        weeks=it.weeks or [],
    )


def _published_plan(db: Session, semester_id: int | None = None) -> Plan | None:
    q = db.query(Plan)
    if semester_id:
        q = q.filter(Plan.semester_id == semester_id)
    pub = q.filter(Plan.status == "PUBLISHED").order_by(Plan.id.desc()).first()
    if pub:
        return pub
    return q.order_by(Plan.id.desc()).first()


@router.get("/timetable", response_model=list[TimetableItem])
def get_timetable(plan_id: int | None = None, semester_id: int | None = None,
                  teacher_id: int | None = None, class_id: int | None = None,
                  classroom_id: int | None = None,
                  db: Session = Depends(get_db), _=Depends(get_current_user)):
    if plan_id:
        plan = db.get(Plan, plan_id)
    else:
        plan = _published_plan(db, semester_id)
    if not plan:
        raise HTTPException(404, "没有已发布的排课方案")
    items = db.query(ScheduleItem).filter(ScheduleItem.plan_id == plan.id).all()
    result = []
    for it in items:
        course = db.get(Course, it.course_id)
        if teacher_id is not None:
            if not course or not any(t.id == teacher_id for t in course.teachers):
                continue
        if class_id is not None:
            if not course or not any(c.id == class_id for c in course.classes):
                continue
        if classroom_id is not None and it.classroom_id != classroom_id:
            continue
        result.append(_item_out(db, it))
    return result


@router.get("/timetable/current")
def get_current_timetable(semester_id: int | None = None,
                          db: Session = Depends(get_db), _=Depends(get_current_user)):
    plan = db.query(Plan)
    if semester_id:
        plan = plan.filter(Plan.semester_id == semester_id)
    plan = plan.order_by(Plan.id.desc()).first()
    if not plan:
        return {"plan_id": None, "items": []}
    items = db.query(ScheduleItem).filter(ScheduleItem.plan_id == plan.id).all()
    return {"plan_id": plan.id, "items": [_item_out(db, i) for i in items]}


# ---------- 冲突检测与微调辅助 ----------
class ConflictCheckIn(BaseModel):
    plan_id: int


@router.post("/conflicts/check")
def check_conflicts(body: ConflictCheckIn,
                    db: Session = Depends(get_db), _=Depends(get_current_user)):
    from app.services.conflict_engine import check_plan
    from app.services.rules_engine import build_ruleset
    plan = db.get(Plan, body.plan_id)
    if not plan:
        raise HTTPException(404, "方案不存在")
    sem = db.get(Semester, plan.semester_id)
    total_weeks = sem.total_weeks if sem else 18
    rs = build_ruleset(db, plan.semester_id, total_weeks)
    items = db.query(ScheduleItem).filter(ScheduleItem.plan_id == plan.id).all()
    conflicts, hard, soft = check_plan(db, items, total_weeks, rs)
    return {
        "plan_id": plan.id,
        "hard_conflicts": hard,
        "soft_score": soft,
        "conflicts": [c.to_dict() for c in conflicts],
    }


class ValidSlotsIn(BaseModel):
    plan_id: int
    item_id: int | None = None
    course_id: int | None = None


@router.post("/timetable/valid-slots")
def get_valid_slots(body: ValidSlotsIn, db: Session = Depends(get_db),
                    _=Depends(get_current_user)):
    """计算某门课程在课表各个时段的放置合法性（供前端拖拽高亮）"""
    from app.services.rules_engine import build_ruleset, expand_weeks
    plan = db.get(Plan, body.plan_id)
    if not plan:
        raise HTTPException(404, "方案不存在")
    sem = db.get(Semester, plan.semester_id)
    total_weeks = sem.total_weeks if sem else 18
    
    item = db.get(ScheduleItem, body.item_id) if body.item_id else None
    course_id = item.course_id if item else body.course_id
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(404, "课程不存在")

    rs = build_ruleset(db, plan.semester_id, total_weeks)
    other_items = db.query(ScheduleItem).filter(
        ScheduleItem.plan_id == plan.id,
        ScheduleItem.id != (item.id if item else -1)
    ).all()

    # 展开本课程周次
    weeks = expand_weeks(course.week_mode, course.week_start, course.week_end,
                         course.week_list, total_weeks)
    teacher_ids = {t.id for t in course.teachers}
    class_ids = {c.id for c in course.classes}
    rooms = {r.id: r for r in db.query(Classroom).filter(Classroom.is_active == True).all()}

    # 预建占用索引
    teacher_occ: dict[int, set[tuple[int, int, int]]] = {}
    class_occ: dict[int, set[tuple[int, int, int]]] = {}
    room_occ: dict[int, set[tuple[int, int, int]]] = {}

    for it in other_items:
        c = db.get(Course, it.course_id)
        if not c:
            continue
        for t in c.teachers:
            for w in (it.weeks or []):
                for p in range(it.period_start, it.period_end + 1):
                    teacher_occ.setdefault(t.id, set()).add((it.day_of_week, p, w))
        for cl in c.classes:
            for w in (it.weeks or []):
                for p in range(it.period_start, it.period_end + 1):
                    class_occ.setdefault(cl.id, set()).add((it.day_of_week, p, w))
        if it.classroom_id:
            for w in (it.weeks or []):
                for p in range(it.period_start, it.period_end + 1):
                    room_occ.setdefault(it.classroom_id, set()).add((it.day_of_week, p, w))

    slot_results = []
    periods_per_day = 12
    for day in range(1, 6):
        for p in [1, 3, 5, 7, 9]:
            p_end = p + course.block_len - 1
            if p_end > periods_per_day:
                continue
            
            # 1. 禁排检查
            reasons = []
            effective_w = [
                w for w in weeks
                if not any(rs.is_blocked_for_course(course, w, day, pp)
                           for pp in range(p, p_end + 1))
            ]
            if not effective_w:
                reasons.append("落入全禁排或教师硬禁排")

            # 2. 教师冲突检查
            for tid in teacher_ids:
                occ = teacher_occ.get(tid, set())
                if any((day, pp, w) in occ for w in effective_w for pp in range(p, p_end + 1)):
                    t_obj = db.get(Teacher, tid)
                    reasons.append(f"任课教师「{t_obj.name if t_obj else tid}」该时段有其它课程冲突")
                    break

            # 3. 班级冲突检查
            for cid in class_ids:
                occ = class_occ.get(cid, set())
                if any((day, pp, w) in occ for w in effective_w for pp in range(p, p_end + 1)):
                    c_obj = db.get(Class, cid)
                    reasons.append(f"班级「{c_obj.name if c_obj else cid}」该时段有其它课程冲突")
                    break

            # 4. 可用教室列表
            avail_rooms = []
            for rid, room in rooms.items():
                if course.room_type_req and room.room_type != course.room_type_req:
                    continue
                if course.class_size and room.capacity < course.class_size:
                    continue
                occ = room_occ.get(rid, set())
                if not any((day, pp, w) in occ for w in effective_w for pp in range(p, p_end + 1)):
                    avail_rooms.append({"id": room.id, "name": room.name, "capacity": room.capacity})

            if not avail_rooms:
                reasons.append("无可用的合适教室")

            valid = (len(reasons) == 0)
            slot_results.append({
                "day_of_week": day,
                "period_start": p,
                "period_end": p_end,
                "valid": valid,
                "reasons": reasons,
                "available_rooms": avail_rooms,
            })

    return {"course_id": course.id, "slots": slot_results}


# ---------- 人工调整与交换 ----------
class ItemAdjustIn(BaseModel):
    item_id: int
    day_of_week: int
    period_start: int
    classroom_id: int | None = None


@router.post("/timetable/item-adjust")
def adjust_schedule_item(body: ItemAdjustIn, db: Session = Depends(get_db),
                         _=Depends(get_current_user)):
    """对具体排课条目进行时间与教室微调"""
    from app.services.conflict_engine import check_plan
    from app.services.rules_engine import build_ruleset, expand_weeks

    item = db.get(ScheduleItem, body.item_id)
    if not item:
        raise HTTPException(404, "排课条目不存在")
    plan = db.get(Plan, item.plan_id)
    if not plan:
        raise HTTPException(404, "排课方案不存在")
    course = db.get(Course, item.course_id)
    if not course:
        raise HTTPException(404, "课程不存在")

    sem = db.get(Semester, plan.semester_id)
    total_weeks = sem.total_weeks if sem else 18
    rs = build_ruleset(db, plan.semester_id, total_weeks)

    item.day_of_week = body.day_of_week
    item.period_start = body.period_start
    item.period_end = body.period_start + course.block_len - 1
    if body.classroom_id:
        item.classroom_id = body.classroom_id
    item.is_manual = True

    # 重新计算有效周
    weeks = [
        w for w in sorted(expand_weeks(course.week_mode, course.week_start,
                                       course.week_end, course.week_list, total_weeks))
        if not any(rs.is_blocked_for_course(course, w, item.day_of_week, p)
                   for p in range(item.period_start, item.period_end + 1))
    ]
    item.weeks = weeks
    db.flush()

    # 冲突复核
    items = db.query(ScheduleItem).filter(ScheduleItem.plan_id == plan.id).all()
    conflicts, hard, soft = check_plan(db, items, total_weeks, rs)
    plan.hard_conflicts = hard
    plan.soft_score = soft
    plan.score = max(0, 100 - (hard * 25) - max(0, int(soft / 5)))
    db.commit()

    return {
        "ok": hard == 0,
        "hard_conflicts": hard,
        "soft_score": soft,
        "plan_score": plan.score,
        "conflicts": [c.to_dict() for c in conflicts],
        "message": "调整成功，无冲突" if hard == 0 else f"调整成功，但存在 {hard} 个冲突",
    }


class SwapItemsIn(BaseModel):
    plan_id: int
    item_a_id: int
    item_b_id: int


@router.post("/timetable/swap")
def swap_schedule_items(body: SwapItemsIn, db: Session = Depends(get_db),
                        _=Depends(get_current_user)):
    """对调两个排课条目的时段与教室"""
    from app.services.conflict_engine import check_plan
    from app.services.rules_engine import build_ruleset

    item_a = db.get(ScheduleItem, body.item_a_id)
    item_b = db.get(ScheduleItem, body.item_b_id)
    if not item_a or not item_b:
        raise HTTPException(404, "排课条目不存在")
    plan = db.get(Plan, body.plan_id)
    if not plan:
        raise HTTPException(404, "排课方案不存在")

    # 交换时段和教室
    item_a.day_of_week, item_b.day_of_week = item_b.day_of_week, item_a.day_of_week
    item_a.period_start, item_b.period_start = item_b.period_start, item_a.period_start
    item_a.period_end, item_b.period_end = item_b.period_end, item_a.period_end
    item_a.classroom_id, item_b.classroom_id = item_b.classroom_id, item_a.classroom_id
    item_a.is_manual = True
    item_b.is_manual = True
    db.flush()

    sem = db.get(Semester, plan.semester_id)
    total_weeks = sem.total_weeks if sem else 18
    rs = build_ruleset(db, plan.semester_id, total_weeks)

    items = db.query(ScheduleItem).filter(ScheduleItem.plan_id == plan.id).all()
    conflicts, hard, soft = check_plan(db, items, total_weeks, rs)
    plan.hard_conflicts = hard
    plan.soft_score = soft
    plan.score = max(0, 100 - (hard * 25) - max(0, int(soft / 5)))
    db.commit()

    return {
        "ok": hard == 0,
        "hard_conflicts": hard,
        "conflicts": [c.to_dict() for c in conflicts],
        "message": "对调成功，无冲突" if hard == 0 else f"对调成功，产生 {hard} 个冲突",
    }


# ---------- 日历导出 (.ics RFC 5545) ----------
@router.get("/timetable/export/ics")
def export_timetable_ics(plan_id: int | None = None,
                        semester_id: int | None = None,
                        teacher_id: int | None = None,
                        class_id: int | None = None,
                        classroom_id: int | None = None,
                        db: Session = Depends(get_db)):
    """导出标准 RFC 5545 iCalendar (.ics) 日历文件"""
    if plan_id:
        plan = db.get(Plan, plan_id)
    else:
        plan = _published_plan(db, semester_id)
    if not plan:
        raise HTTPException(404, "未找到排课方案")

    semester = db.get(Semester, plan.semester_id)
    if not semester:
        raise HTTPException(404, "未找到学期定义")

    # 获取节次时间映射
    period_times = {}
    periods = db.query(DayPeriodDef).filter(DayPeriodDef.semester_id == semester.id).all()
    for p in periods:
        period_times[p.period_no] = (p.start_time, p.end_time)

    # 默认时间表 (8:00开始，每节45分钟，课间10分钟)
    def default_period_time(p_no: int):
        base_starts = {
            1: "08:00", 2: "08:50", 3: "10:00", 4: "10:50",
            5: "14:00", 6: "14:50", 7: "16:00", 8: "16:50",
            9: "19:00", 10: "19:50", 11: "20:40", 12: "21:30"
        }
        base_ends = {
            1: "08:45", 2: "09:35", 3: "10:45", 4: "11:35",
            5: "14:45", 6: "15:35", 7: "16:45", 8: "17:35",
            9: "19:45", 10: "20:35", 11: "21:25", 12: "22:15"
        }
        return base_starts.get(p_no, "08:00"), base_ends.get(p_no, "08:45")

    items = db.query(ScheduleItem).filter(ScheduleItem.plan_id == plan.id).all()
    cal_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//NOAH Smart Course Scheduler//CN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{semester.name} 课程表",
        "X-WR-TIMEZONE:Asia/Shanghai",
    ]

    # 学期第1周周一日期
    sem_start = semester.start_date
    sem_monday = sem_start - timedelta(days=sem_start.weekday())

    for it in items:
        course = db.get(Course, it.course_id)
        if not course:
            continue
        if teacher_id and not any(t.id == teacher_id for t in course.teachers):
            continue
        if class_id and not any(c.id == class_id for c in course.classes):
            continue
        if classroom_id and it.classroom_id != classroom_id:
            continue

        room = db.get(Classroom, it.classroom_id) if it.classroom_id else None
        teacher_str = "、".join(t.name for t in course.teachers)
        class_str = "、".join(c.name for c in course.classes)
        room_str = room.name if room else "待定教室"

        # 节次起止时间
        if it.period_start in period_times:
            s_time = period_times[it.period_start][0].strftime("%H%M%S")
        else:
            s_time = default_period_time(it.period_start)[0].replace(":", "") + "00"

        if it.period_end in period_times:
            e_time = period_times[it.period_end][1].strftime("%H%M%S")
        else:
            e_time = default_period_time(it.period_end)[1].replace(":", "") + "00"

        for w in (it.weeks or []):
            event_date = sem_monday + timedelta(weeks=w - 1, days=it.day_of_week - 1)
            date_str = event_date.strftime("%Y%m%d")
            dtstart = f"{date_str}T{s_time}"
            dtend = f"{date_str}T{e_time}"
            uid = f"course-{it.id}-w{w}-{date_str}@coursescheduler"

            cal_lines.extend([
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}",
                f"DTSTART;TZID=Asia/Shanghai:{dtstart}",
                f"DTEND;TZID=Asia/Shanghai:{dtend}",
                f"SUMMARY:{course.name} ({room_str})",
                f"LOCATION:{room_str}",
                f"DESCRIPTION:任课教师: {teacher_str}\\n上课班级: {class_str}\\n第{w}周 星期{it.day_of_week} 第{it.period_start}~{it.period_end}节",
                "STATUS:CONFIRMED",
                "END:VEVENT",
            ])

    cal_lines.append("END:VCALENDAR")
    ics_data = "\r\n".join(cal_lines)
    return Response(
        content=ics_data,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="timetable-{semester.name}.ics"'},
    )


# ---------- 统计 ----------
@router.get("/stats/summary")
def stats_summary(semester_id: int | None = None,
                  db: Session = Depends(get_db), _=Depends(get_current_user)):
    courses = db.query(Course)
    if semester_id:
        courses = courses.filter(Course.semester_id == semester_id)
    courses = courses.all()
    plan = _published_plan(db, semester_id)
    items = []
    if plan:
        items = db.query(ScheduleItem).filter(ScheduleItem.plan_id == plan.id).all()

    # 课时统计
    course_stats = []
    for c in courses:
        scheduled = 0
        for it in items:
            if it.course_id == c.id:
                scheduled += len(it.weeks or []) * (it.period_end - it.period_start + 1)
        course_stats.append({
            "course_id": c.id, "course_name": c.name,
            "plan_hours": c.total_hours, "scheduled_hours": scheduled,
            "gap": max(0, c.total_hours - scheduled),
        })

    # 教室利用率
    room_stats = []
    rooms = db.query(Classroom).all()
    for r in rooms:
        used = sum(1 for it in items if it.classroom_id == r.id)
        room_stats.append({
            "classroom_id": r.id, "classroom_name": r.name,
            "capacity": r.capacity, "room_type": r.room_type,
            "occupied_slots": used,
        })

    # 教师工作量
    teacher_stats = []
    for t in db.query(Teacher).all():
        hours = 0
        for it in items:
            course = db.get(Course, it.course_id)
            if course and any(tt.id == t.id for tt in course.teachers):
                hours += len(it.weeks or []) * (it.period_end - it.period_start + 1)
        teacher_stats.append({"teacher_id": t.id, "teacher_name": t.name,
                              "total_hours": hours})

    return {
        "course_count": len(courses),
        "plan": {"id": plan.id, "name": plan.name} if plan else None,
        "course_stats": course_stats,
        "room_stats": room_stats,
        "teacher_stats": teacher_stats,
    }
