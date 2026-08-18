"""安全与权限依赖：JWT 解析与 RBAC 角色控制"""
from typing import Callable, Optional

import jwt
from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import SysUser

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme),
    db: Session = Depends(get_db),
) -> SysUser:
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录，请先登录")
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY,
                             algorithms=[settings.ALGORITHM])
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    user = db.get(SysUser, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="用户不存在或已停用")
    return user


def require_admin(user: SysUser = Depends(get_current_user)) -> SysUser:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="无权限：此操作仅限教务管理员")
    return user


def require_role(allowed_roles: list[str]) -> Callable:
    """RBAC 角色权限依赖检查器"""
    def _role_checker(user: SysUser = Depends(get_current_user)) -> SysUser:
        if user.role not in allowed_roles and user.role != "admin":
            raise HTTPException(
                status_code=403,
                detail=f"权限不足：当前角色「{user.role}」不可访问该功能",
            )
        return user
    return _role_checker


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[SysUser]:
    if credentials is None:
        return None
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY,
                             algorithms=[settings.ALGORITHM])
        user_id = int(payload["sub"])
        return db.get(SysUser, user_id)
    except Exception:
        return None
