"""自动排课算法：动态 MRV 贪心构造 + 隔日分散度与负荷均衡约束 + 模拟退火局部搜索

阶段0: 数据准备 + 必然无解预检
阶段1: 贪心构造（动态 MRV + 连排优先 + 课程隔日分散 + 每日负荷均衡）
阶段2: 局部搜索（模拟退火优化软约束与分散度）
阶段3: 周次展开 + 结果整理 + 冲突复核
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.models import (
    Classroom, Course, Plan, ScheduleItem,
)
from app.services.rules_engine import RuleSet, build_ruleset, expand_weeks

WORKDAYS = [1, 2, 3, 4, 5]  # 周一~周五


@dataclass
class Placement:
    """一门课的一个时间槽分配"""
    day: int
    period_start: int
    period_end: int
    room_id: int


@dataclass
class CourseAlloc:
    course: Course
    placements: list[Placement] = field(default_factory=list)


def _periods_per_day(db: Session, semester_id: int) -> int:
    from app.models import DayPeriodDef
    p = db.query(DayPeriodDef).filter(DayPeriodDef.semester_id == semester_id)
    return p.count() if p.count() > 0 else 12


def schedule(db: Session, semester_id: int, total_weeks: int,
             time_budget: float = 30.0, seed: int = 42,
             max_weekly_frequency_cap: int = 6) -> dict:
    """主入口。返回 {plan_id, score, hard_conflicts, unplaced, report} 或错误"""
    random.seed(seed)
    courses = db.query(Course).filter(Course.semester_id == semester_id).all()
    if not courses:
        return {"error": "本学期没有课程"}

    periods_per_day = _periods_per_day(db, semester_id)
    rooms = {r.id: r for r in db.query(Classroom).filter(Classroom.is_active == True).all()}

    # 全局规则及教师规则集
    rs = build_ruleset(db, semester_id, total_weeks)

    # 课程周集合
    course_weeks: dict[int, set[int]] = {
        c.id: expand_weeks(c.week_mode, c.week_start, c.week_end, c.week_list, total_weeks)
        for c in courses
    }

    # ---- 阶段0：候选槽生成 ----
    cand: dict[int, list[tuple[int, int]]] = {}
    for c in courses:
        slots = []
        weeks = course_weeks[c.id]
        for day in WORKDAYS:
            for p in range(1, periods_per_day - c.block_len + 2):
                # 检查该时段是否对该课程完全禁排
                avail_weeks = [
                    w for w in weeks
                    if not any(rs.is_blocked_for_course(c, w, day, pp)
                               for pp in range(p, p + c.block_len))
                ]
                if avail_weeks:
                    slots.append((day, p))
        cand[c.id] = slots

    # 预检：无可用槽的课程
    unsat = [c for c in courses if not cand[c.id]]
    if unsat:
        return {
            "error": "存在无可用时间槽的课程",
            "unplaced_detail": [
                {"course_id": c.id, "course_name": c.name, "reason":
                 f"可用时间槽为0（连排{c.block_len}节，受禁排或教师硬偏好限制）"}
                for c in unsat
            ],
        }

    # ---- 阶段1：贪心构造 ----
    placed: dict[int, CourseAlloc] = {}
    occupied_teacher: dict[int, set[tuple[int, int, int]]] = {}  # teacher -> (day, period, week)
    occupied_class: dict[int, set[tuple[int, int, int]]] = {}    # class -> (day, period, week)
    occupied_room: dict[int, set[tuple[int, int, int]]] = {}     # room -> (day, period, week)

    # 每日负荷统计 (id, day, week) -> count
    teacher_daily_load: dict[tuple[int, int, int], int] = {}
    class_daily_load: dict[tuple[int, int, int], int] = {}

    def freq_needed(c: Course) -> int:
        return c.class_count or max(1, round(c.weekly_hours / c.block_len))

    def effective_weeks(c: Course, day: int, p: int) -> set[int]:
        weeks = course_weeks[c.id]
        return {
            w for w in weeks
            if not any(rs.is_blocked_for_course(c, w, day, pp)
                       for pp in range(p, p + c.block_len))
        }

    def slot_free(c: Course, day: int, p: int) -> bool:
        weeks = effective_weeks(c, day, p)
        if not weeks:
            return False
        # 教师冲突
        for t in c.teachers:
            occ = occupied_teacher.setdefault(t.id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    if (day, pp, w) in occ:
                        return False
        # 班级冲突
        for cl in c.classes:
            occ = occupied_class.setdefault(cl.id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    if (day, pp, w) in occ:
                        return False
        return True

    def occupy(c: Course, day: int, p: int, room_id: int):
        weeks = effective_weeks(c, day, p)
        for t in c.teachers:
            occ = occupied_teacher.setdefault(t.id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    occ.add((day, pp, w))
                    key = (t.id, day, w)
                    teacher_daily_load[key] = teacher_daily_load.get(key, 0) + 1
        for cl in c.classes:
            occ = occupied_class.setdefault(cl.id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    occ.add((day, pp, w))
                    key = (cl.id, day, w)
                    class_daily_load[key] = class_daily_load.get(key, 0) + 1
        if room_id:
            occ = occupied_room.setdefault(room_id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    occ.add((day, pp, w))

    def free_slot(c: Course, day: int, p: int, room_id: int):
        weeks = effective_weeks(c, day, p)
        for t in c.teachers:
            occ = occupied_teacher.get(t.id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    occ.discard((day, pp, w))
                    key = (t.id, day, w)
                    if key in teacher_daily_load:
                        teacher_daily_load[key] = max(0, teacher_daily_load[key] - 1)
        for cl in c.classes:
            occ = occupied_class.get(cl.id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    occ.discard((day, pp, w))
                    key = (cl.id, day, w)
                    if key in class_daily_load:
                        class_daily_load[key] = max(0, class_daily_load[key] - 1)
        if room_id:
            occ = occupied_room.get(room_id, set())
            for w in weeks:
                for pp in range(p, p + c.block_len):
                    occ.discard((day, pp, w))

    def pick_room(c: Course, day: int, p: int) -> Optional[int]:
        weeks = effective_weeks(c, day, p)
        if not weeks:
            return None
        candidates = []
        for rid, room in rooms.items():
            if c.room_type_req and room.room_type != c.room_type_req:
                continue
            if c.class_size and room.capacity < c.class_size:
                continue
            occ = occupied_room.get(rid, set())
            if any((day, pp, w) in occ for w in weeks for pp in range(p, p + c.block_len)):
                continue
            # 优先选择容量最贴合的教室（避免大教室浪费）
            fit_penalty = (room.capacity - (c.class_size or 30)) if room.capacity >= (c.class_size or 30) else 0
            candidates.append((fit_penalty, rid))
        if not candidates:
            return None
        candidates.sort()
        return candidates[0][1]

    def calc_slot_score(c: Course, day: int, p: int, current_placements: list[Placement]) -> float:
        """计算槽位得分：基础规则 + 课程隔日分散度 + 每日负荷均衡"""
        weeks = effective_weeks(c, day, p)
        score = 0.0

        # 1. 基础软规则得分
        for w in weeks:
            for pp in range(p, p + c.block_len):
                score += rs.get_course_soft_score(c, w, day, pp)

        # 2. 课程分散度约束 (Course Dispersion)
        for existing in current_placements:
            diff = abs(day - existing.day)
            if diff == 0:
                score += 80.0  # 同一天排两次：重罚
            elif diff == 1:
                score += 25.0  # 连续两天排：轻罚
            elif diff in (2, 3):
                score -= 30.0  # 隔1~2天排（如周一与周三/周四）：明显奖励

        # 3. 每日负荷均衡约束 (Daily Load Balance)
        for t in c.teachers:
            limit = rs.teacher_daily_limit.get(t.id, 6)
            for w in weeks:
                cur_load = teacher_daily_load.get((t.id, day, w), 0)
                if cur_load + c.block_len > limit:
                    score += 40.0 * (cur_load + c.block_len - limit)
        for cl in c.classes:
            for w in weeks:
                cur_load = class_daily_load.get((cl.id, day, w), 0)
                if cur_load + c.block_len > 6:
                    score += 30.0 * (cur_load + c.block_len - 6)

        return score

    # 排序：动态 MRV
    remaining = list(courses)
    for c in courses:
        placed[c.id] = CourseAlloc(course=c, placements=[])

    while remaining:
        def count_avail(c: Course) -> int:
            return sum(1 for (day, p) in cand[c.id] if slot_free(c, day, p))

        remaining.sort(key=lambda c: (
            count_avail(c),                      # MRV：可用槽少的先排
            -c.block_len,                        # 连排多的先排
            -(1 if c.room_type_req else 0),      # 有特殊教室要求的先排
            -(c.class_size or 0),                # 人多的先排
        ))
        c = remaining[0]
        freq = freq_needed(c)
        alloc = placed[c.id]

        for _ in range(freq):
            best = None
            best_score = float("inf")
            for (day, p) in cand[c.id]:
                if not slot_free(c, day, p):
                    continue
                room_id = pick_room(c, day, p)
                if room_id is None:
                    continue
                score = calc_slot_score(c, day, p, alloc.placements)
                if score < best_score:
                    best_score = score
                    best = Placement(day, p, p + c.block_len - 1, room_id)
            if best is None:
                break
            occupy(c, best.day, best.period_start, best.room_id)
            alloc.placements.append(best)

        remaining.remove(c)

    # ---- 阶段2：局部搜索（模拟退火优化软约束与分散度）----
    placed_course_ids = [c.id for c in courses if len(placed[c.id].placements) == freq_needed(c)]
    if placed_course_ids:
        iters = min(3000, max(400, int(time_budget * 80)))
        temp = 100.0
        cooling_rate = 0.995

        for _ in range(iters):
            cid = random.choice(placed_course_ids)
            c = next(x for x in courses if x.id == cid)
            alloc = placed[cid]
            if not alloc.placements:
                continue
            idx = random.randrange(len(alloc.placements))
            old = alloc.placements[idx]
            
            # 当前其它排课位置（用于分散度比较）
            other_placements = [p for i, p in enumerate(alloc.placements) if i != idx]
            old_score = calc_slot_score(c, old.day, old.period_start, other_placements)
            
            free_slot(c, old.day, old.period_start, old.room_id)

            # 随机挑选新槽位测试
            legal_candidates = []
            for (day, p) in cand[c.id]:
                if not slot_free(c, day, p):
                    continue
                rid = pick_room(c, day, p)
                if rid is None:
                    continue
                new_score = calc_slot_score(c, day, p, other_placements)
                legal_candidates.append((new_score, day, p, rid))

            if legal_candidates:
                legal_candidates.sort(key=lambda x: x[0])
                best_new_score, b_day, b_p, b_rid = legal_candidates[0]
                delta = best_new_score - old_score
                # 接受更优解，或以退火概率接受次优解以跳出局部极值
                if delta < 0 or (temp > 1.0 and random.random() < 2.718 ** (-delta / temp)):
                    alloc.placements[idx] = Placement(b_day, b_p, b_p + c.block_len - 1, b_rid)
                    occupy(c, b_day, b_p, b_rid)
                else:
                    occupy(c, old.day, old.period_start, old.room_id)
            else:
                occupy(c, old.day, old.period_start, old.room_id)

            temp *= cooling_rate

    # ---- 阶段3：结果整理与入库 ----
    unplaced = [c for c in courses if len(placed[c.id].placements) < freq_needed(c)]

    plan = Plan(
        semester_id=semester_id,
        name=f"智能排课方案 {random.randint(1000, 9999)}",
        status="DRAFT",
    )
    db.add(plan)
    db.flush()

    for c in courses:
        alloc = placed[c.id]
        for pl in alloc.placements:
            weeks = sorted(effective_weeks(c, pl.day, pl.period_start))
            if not weeks:
                continue
            item = ScheduleItem(
                plan_id=plan.id,
                course_id=c.id,
                classroom_id=pl.room_id,
                day_of_week=pl.day,
                period_start=pl.period_start,
                period_end=pl.period_end,
                weeks=weeks,
                teacher_id=c.teachers[0].id if c.teachers else None,
            )
            db.add(item)

    db.flush()

    # 冲突复核与评分
    from app.services.conflict_engine import check_plan
    items = plan.items
    conflicts, hard, soft = check_plan(db, items, total_weeks, rs)
    
    # 综合方案评分：100 减去冲突和软惩罚
    final_score = max(0, 100 - (hard * 25) - max(0, int(soft / 5)))
    plan.score = final_score
    plan.soft_score = soft
    plan.hard_conflicts = hard
    plan.unplaced = len(unplaced)
    db.commit()

    unplaced_detail = [
        {"course_id": c.id, "course_name": c.name,
         "reason": f"需每周{freq_needed(c)}个时间槽，仅排入{len(placed[c.id].placements)}个（约束较紧或教室资源不足）"}
        for c in unplaced
    ]

    return {
        "plan_id": plan.id,
        "plan_name": plan.name,
        "score": plan.score,
        "hard_conflicts": hard,
        "soft_score": soft,
        "unplaced": len(unplaced),
        "conflicts": [cf.to_dict() for cf in conflicts[:100]],
        "unplaced_detail": unplaced_detail,
        "course_count": len(courses),
    }
