"""基础数据 API：学期/教师/班级/教室/课程"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import (
    Class, Classroom, Course, CourseClass, CourseTeacher,
    DayPeriodDef, Semester, Teacher,
)
from app.schemas import (
    ClassIn, ClassOut, ClassroomIn, ClassroomOut, CourseIn, CourseOut,
    PeriodDefIn, SemesterDetailOut, SemesterIn, SemesterOut,
    TeacherIn, TeacherOut,
)

router = APIRouter(prefix="/api", tags=["master-data"])


# ---------- 学期 ----------
@router.get("/semesters", response_model=list[SemesterOut])
def list_semesters(db: Session = Depends(get_db),
                   _=Depends(get_current_user)):
    return db.query(Semester).order_by(Semester.id.desc()).all()


@router.get("/semesters/{sid}", response_model=SemesterDetailOut)
def get_semester(sid: int, db: Session = Depends(get_db),
                 _=Depends(get_current_user)):
    sem = db.get(Semester, sid)
    if not sem:
        raise HTTPException(404, "学期不存在")
    return sem


@router.post("/semesters", response_model=SemesterDetailOut, status_code=201)
def create_semester(body: SemesterIn, db: Session = Depends(get_db),
                    _=Depends(get_current_user)):
    sem = Semester(name=body.name, start_date=body.start_date,
                   end_date=body.end_date, total_weeks=body.total_weeks)
    db.add(sem)
    db.flush()
    for pd in body.periods:
        db.add(DayPeriodDef(semester_id=sem.id, period_no=pd.period_no,
                            start_time=pd.start_time, end_time=pd.end_time,
                            section=pd.section))
    db.commit()
    db.refresh(sem)
    return sem


@router.put("/semesters/{sid}", response_model=SemesterDetailOut)
def update_semester(sid: int, body: SemesterIn, db: Session = Depends(get_db),
                    _=Depends(get_current_user)):
    sem = db.get(Semester, sid)
    if not sem:
        raise HTTPException(404, "学期不存在")
    sem.name = body.name
    sem.start_date = body.start_date
    sem.end_date = body.end_date
    sem.total_weeks = body.total_weeks
    if body.periods:
        db.query(DayPeriodDef).filter_by(semester_id=sid).delete()
        for pd in body.periods:
            db.add(DayPeriodDef(semester_id=sem.id, period_no=pd.period_no,
                                start_time=pd.start_time, end_time=pd.end_time,
                                section=pd.section))
    db.commit()
    db.refresh(sem)
    return sem


@router.delete("/semesters/{sid}", status_code=204)
def delete_semester(sid: int, db: Session = Depends(get_db),
                    _=Depends(get_current_user)):
    sem = db.get(Semester, sid)
    if not sem:
        raise HTTPException(404, "学期不存在")
    db.delete(sem)
    db.commit()


# ---------- 教师 ----------
@router.get("/teachers", response_model=list[TeacherOut])
def list_teachers(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Teacher).order_by(Teacher.id).all()


@router.post("/teachers", response_model=TeacherOut, status_code=201)
def create_teacher(body: TeacherIn, db: Session = Depends(get_db),
                   _=Depends(get_current_user)):
    t = Teacher(**body.model_dump())
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.put("/teachers/{tid}", response_model=TeacherOut)
def update_teacher(tid: int, body: TeacherIn, db: Session = Depends(get_db),
                   _=Depends(get_current_user)):
    t = db.get(Teacher, tid)
    if not t:
        raise HTTPException(404, "教师不存在")
    for k, v in body.model_dump().items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return t


@router.delete("/teachers/{tid}", status_code=204)
def delete_teacher(tid: int, db: Session = Depends(get_db),
                   _=Depends(get_current_user)):
    t = db.get(Teacher, tid)
    if not t:
        raise HTTPException(404, "教师不存在")
    t.is_active = False
    db.commit()


# ---------- 班级 ----------
@router.get("/classes", response_model=list[ClassOut])
def list_classes(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Class).order_by(Class.id).all()


@router.post("/classes", response_model=ClassOut, status_code=201)
def create_class(body: ClassIn, db: Session = Depends(get_db),
                 _=Depends(get_current_user)):
    c = Class(**body.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.put("/classes/{cid}", response_model=ClassOut)
def update_class(cid: int, body: ClassIn, db: Session = Depends(get_db),
                 _=Depends(get_current_user)):
    c = db.get(Class, cid)
    if not c:
        raise HTTPException(404, "班级不存在")
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


@router.delete("/classes/{cid}", status_code=204)
def delete_class(cid: int, db: Session = Depends(get_db),
                 _=Depends(get_current_user)):
    c = db.get(Class, cid)
    if not c:
        raise HTTPException(404, "班级不存在")
    db.delete(c)
    db.commit()


# ---------- 教室 ----------
@router.get("/classrooms", response_model=list[ClassroomOut])
def list_classrooms(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Classroom).order_by(Classroom.id).all()


@router.post("/classrooms", response_model=ClassroomOut, status_code=201)
def create_classroom(body: ClassroomIn, db: Session = Depends(get_db),
                     _=Depends(get_current_user)):
    c = Classroom(**body.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.put("/classrooms/{rid}", response_model=ClassroomOut)
def update_classroom(rid: int, body: ClassroomIn, db: Session = Depends(get_db),
                     _=Depends(get_current_user)):
    c = db.get(Classroom, rid)
    if not c:
        raise HTTPException(404, "教室不存在")
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


@router.delete("/classrooms/{rid}", status_code=204)
def delete_classroom(rid: int, db: Session = Depends(get_db),
                     _=Depends(get_current_user)):
    c = db.get(Classroom, rid)
    if not c:
        raise HTTPException(404, "教室不存在")
    c.is_active = False
    db.commit()


# ---------- 课程 ----------
def _course_out(db: Session, course: Course) -> CourseOut:
    return CourseOut(
        id=course.id, semester_id=course.semester_id, course_no=course.course_no,
        name=course.name, credit=float(course.credit or 0),
        total_hours=course.total_hours, weekly_hours=course.weekly_hours,
        class_count=course.class_count, class_size=course.class_size,
        room_type_req=course.room_type_req, block_len=course.block_len,
        week_mode=course.week_mode, week_start=course.week_start,
        week_end=course.week_end, week_list=course.week_list,
        remark=course.remark,
        class_ids=[c.id for c in course.classes],
        teacher_ids=[t.id for t in course.teachers],
        teacher_names=[t.name for t in course.teachers],
    )


@router.get("/courses", response_model=list[CourseOut])
def list_courses(semester_id: int | None = None,
                 db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(Course)
    if semester_id:
        q = q.filter(Course.semester_id == semester_id)
    return [_course_out(db, c) for c in q.all()]


@router.get("/courses/{cid}", response_model=CourseOut)
def get_course(cid: int, db: Session = Depends(get_db),
               _=Depends(get_current_user)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(404, "课程不存在")
    return _course_out(db, c)


@router.post("/courses", response_model=CourseOut, status_code=201)
def create_course(body: CourseIn, db: Session = Depends(get_db),
                  _=Depends(get_current_user)):
    data = body.model_dump(exclude={"class_ids", "teacher_ids"})
    # 自动计算人数与每周频次
    if not data.get("class_size"):
        class_ids = body.class_ids
        total = sum((db.get(Class, cid).student_count or 0) for cid in class_ids
                    if db.get(Class, cid))
        data["class_size"] = total
    if not data.get("class_count"):
        data["class_count"] = max(1, round(data["weekly_hours"] / data["block_len"]))
    c = Course(**data)
    db.add(c)
    db.flush()
    for cid in body.class_ids:
        db.add(CourseClass(course_id=c.id, class_id=cid))
    for tid in body.teacher_ids:
        db.add(CourseTeacher(course_id=c.id, teacher_id=tid, role="MAIN"))
    db.commit()
    db.refresh(c)
    return _course_out(db, c)


@router.put("/courses/{cid}", response_model=CourseOut)
def update_course(cid: int, body: CourseIn, db: Session = Depends(get_db),
                  _=Depends(get_current_user)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(404, "课程不存在")
    data = body.model_dump(exclude={"class_ids", "teacher_ids"})
    if not data.get("class_size"):
        class_ids = body.class_ids
        total = sum((db.get(Class, cc).student_count or 0) for cc in class_ids
                    if db.get(Class, cc))
        data["class_size"] = total
    if not data.get("class_count"):
        data["class_count"] = max(1, round(data["weekly_hours"] / data["block_len"]))
    for k, v in data.items():
        setattr(c, k, v)
    db.query(CourseClass).filter(CourseClass.course_id == cid).delete()
    db.query(CourseTeacher).filter(CourseTeacher.course_id == cid).delete()
    for cc in body.class_ids:
        db.add(CourseClass(course_id=cid, class_id=cc))
    for tt in body.teacher_ids:
        db.add(CourseTeacher(course_id=cid, teacher_id=tt, role="MAIN"))
    db.commit()
    db.refresh(c)
    return _course_out(db, c)


@router.delete("/courses/{cid}", status_code=204)
def delete_course(cid: int, db: Session = Depends(get_db),
                  _=Depends(get_current_user)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(404, "课程不存在")
    db.delete(c)
    db.commit()
