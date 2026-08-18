"""规则 API：全局禁排 / 周禁排 / 教师偏好"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import GlobalBlackout, TeacherPreference, WeekBlackout
from app.schemas import (
    GlobalBlackoutIn, GlobalBlackoutOut, PreferenceIn, PreferenceOut,
    WeekBlackoutIn, WeekBlackoutOut,
)

router = APIRouter(prefix="/api/rules", tags=["rules"])


# ---------- 全局禁排 ----------
@router.get("/global-blackouts", response_model=list[GlobalBlackoutOut])
def list_global(semester_id: int | None = None,
                db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(GlobalBlackout)
    if semester_id:
        q = q.filter(GlobalBlackout.semester_id == semester_id)
    return q.all()


@router.post("/global-blackouts", response_model=GlobalBlackoutOut, status_code=201)
def create_global(body: GlobalBlackoutIn, db: Session = Depends(get_db),
                  _=Depends(get_current_user)):
    g = GlobalBlackout(**body.model_dump())
    db.add(g)
    db.commit()
    db.refresh(g)
    return g


@router.put("/global-blackouts/{gid}", response_model=GlobalBlackoutOut)
def update_global(gid: int, body: GlobalBlackoutIn, db: Session = Depends(get_db),
                  _=Depends(get_current_user)):
    g = db.get(GlobalBlackout, gid)
    if not g:
        raise HTTPException(404, "规则不存在")
    for k, v in body.model_dump().items():
        setattr(g, k, v)
    db.commit()
    db.refresh(g)
    return g


@router.delete("/global-blackouts/{gid}", status_code=204)
def delete_global(gid: int, db: Session = Depends(get_db),
                  _=Depends(get_current_user)):
    g = db.get(GlobalBlackout, gid)
    if not g:
        raise HTTPException(404, "规则不存在")
    db.delete(g)
    db.commit()


# ---------- 周禁排 ----------
@router.get("/week-blackouts", response_model=list[WeekBlackoutOut])
def list_week(semester_id: int | None = None,
              db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(WeekBlackout)
    if semester_id:
        q = q.filter(WeekBlackout.semester_id == semester_id)
    return q.all()


@router.post("/week-blackouts", response_model=WeekBlackoutOut, status_code=201)
def create_week(body: WeekBlackoutIn, db: Session = Depends(get_db),
                _=Depends(get_current_user)):
    w = WeekBlackout(**body.model_dump())
    db.add(w)
    db.commit()
    db.refresh(w)
    return w


@router.put("/week-blackouts/{wid}", response_model=WeekBlackoutOut)
def update_week(wid: int, body: WeekBlackoutIn, db: Session = Depends(get_db),
                _=Depends(get_current_user)):
    w = db.get(WeekBlackout, wid)
    if not w:
        raise HTTPException(404, "规则不存在")
    for k, v in body.model_dump().items():
        setattr(w, k, v)
    db.commit()
    db.refresh(w)
    return w


@router.delete("/week-blackouts/{wid}", status_code=204)
def delete_week(wid: int, db: Session = Depends(get_db),
                _=Depends(get_current_user)):
    w = db.get(WeekBlackout, wid)
    if not w:
        raise HTTPException(404, "规则不存在")
    db.delete(w)
    db.commit()


# ---------- 教师偏好 ----------
@router.get("/preferences", response_model=list[PreferenceOut])
def list_preferences(teacher_id: int | None = None, semester_id: int | None = None,
                     db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(TeacherPreference)
    if teacher_id:
        q = q.filter(TeacherPreference.teacher_id == teacher_id)
    if semester_id:
        q = q.filter(TeacherPreference.semester_id == semester_id)
    return q.all()


@router.post("/preferences", response_model=PreferenceOut, status_code=201)
def create_preference(body: PreferenceIn, db: Session = Depends(get_db),
                      _=Depends(get_current_user)):
    p = TeacherPreference(**body.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.put("/preferences/{pid}", response_model=PreferenceOut)
def update_preference(pid: int, body: PreferenceIn, db: Session = Depends(get_db),
                      _=Depends(get_current_user)):
    p = db.get(TeacherPreference, pid)
    if not p:
        raise HTTPException(404, "偏好不存在")
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


@router.delete("/preferences/{pid}", status_code=204)
def delete_preference(pid: int, db: Session = Depends(get_db),
                      _=Depends(get_current_user)):
    p = db.get(TeacherPreference, pid)
    if not p:
        raise HTTPException(404, "偏好不存在")
    db.delete(p)
    db.commit()


@router.post("/preferences/batch", response_model=dict, status_code=201)
def batch_create_preferences(body: list[PreferenceIn],
                             db: Session = Depends(get_db),
                             _=Depends(get_current_user)):
    """批量创建偏好（网格涂色保存用）"""
    created = 0
    for item in body:
        p = TeacherPreference(**item.model_dump())
        db.add(p)
        created += 1
    db.commit()
    return {"created": created}
