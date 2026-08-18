"""认证与用户权限管理系统 (RBAC)"""
from datetime import datetime, timedelta
from typing import Optional

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.config import settings
from app.core.database import get_db
from app.models import SysUser, Teacher
from pydantic import BaseModel

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    role: str
    teacher_id: Optional[int] = None
    teacher_name: Optional[str] = None
    is_active: bool = True
    created_at: Optional[datetime] = None
    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserCreateIn(BaseModel):
    username: str
    password: str
    role: str = "teacher"  # admin / teacher / student / viewer
    teacher_id: Optional[int] = None
    is_active: bool = True


class UserUpdateIn(BaseModel):
    role: Optional[str] = None
    teacher_id: Optional[int] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str


def create_access_token(user: SysUser) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user.id), "role": user.role, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def hash_password(pwd: str) -> str:
    return bcrypt.hashpw(pwd.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(pwd: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pwd.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def _format_user_out(db: Session, user: SysUser) -> UserOut:
    t_name = None
    if user.teacher_id:
        t = db.get(Teacher, user.teacher_id)
        if t:
            t_name = t.name
    return UserOut(
        id=user.id,
        username=user.username,
        role=user.role,
        teacher_id=user.teacher_id,
        teacher_name=t_name,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(SysUser).filter(SysUser.username == body.username).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被停用，请联系管理员")
    return TokenOut(
        access_token=create_access_token(user),
        user=_format_user_out(db, user),
    )


@router.get("/me", response_model=UserOut)
def get_me(current_user: SysUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return _format_user_out(db, current_user)


@router.post("/change-password")
def change_password(body: ChangePasswordIn, current_user: SysUser = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    if not verify_password(body.old_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="原密码不正确")
    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码长度不能少于6位")
    current_user.password_hash = hash_password(body.new_password)
    db.commit()
    return {"message": "密码修改成功"}


# ---------- 角色与权限元数据 ----------
@router.get("/roles")
def get_roles():
    """返回系统中定义的所有角色及权限范围说明"""
    return [
        {
            "code": "admin",
            "name": "教务/系统管理员",
            "description": "拥有全量管理权限：基础数据维护、规则配置、算法排课、课表微调、方案发布、用户与权限管理",
            "permissions": ["all"],
        },
        {
            "code": "teacher",
            "name": "任课教师",
            "description": "教师权限：查看个人/班级课表、维护个人禁排与偏好、导出个人日历 (.ics)",
            "permissions": ["view_timetable", "edit_preference", "export_ics", "view_reports"],
        },
        {
            "code": "student",
            "name": "学生 / 只读",
            "description": "学生与访客权限：查看已发布的班级/教室/课程课表、导出课表与日历",
            "permissions": ["view_timetable", "export_ics"],
        },
    ]


# ---------- 用户管理 (仅管理员) ----------
@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _=Depends(require_admin)):
    users = db.query(SysUser).order_by(SysUser.id.asc()).all()
    return [_format_user_out(db, u) for u in users]


@router.post("/users", response_model=UserOut)
def create_user(body: UserCreateIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    if db.query(SysUser).filter(SysUser.username == body.username).first():
        raise HTTPException(status_code=400, detail="该用户名已存在")
    
    user = SysUser(
        username=body.username.strip(),
        password_hash=hash_password(body.password),
        role=body.role,
        teacher_id=body.teacher_id,
        is_active=body.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _format_user_out(db, user)


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserUpdateIn, db: Session = Depends(get_db),
                current_user: SysUser = Depends(require_admin)):
    user = db.get(SysUser, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    if body.role is not None:
        user.role = body.role
    if body.teacher_id is not None:
        user.teacher_id = body.teacher_id if body.teacher_id > 0 else None
    if body.is_active is not None:
        # 防止管理员禁用自己
        if user.id == current_user.id and not body.is_active:
            raise HTTPException(status_code=400, detail="不能禁用当前登录的管理员账号")
        user.is_active = body.is_active
    if body.password:
        if len(body.password) < 6:
            raise HTTPException(status_code=400, detail="新密码长度不能少于6位")
        user.password_hash = hash_password(body.password)
        
    db.commit()
    db.refresh(user)
    return _format_user_out(db, user)


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db),
                current_user: SysUser = Depends(require_admin)):
    user = db.get(SysUser, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="不能删除当前登录的管理员账号")
    
    db.delete(user)
    db.commit()
