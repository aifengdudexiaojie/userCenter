"""FastAPI 依赖：把"会话"、"当前用户"、"权限检查"注入路由。

本文件职责：
    统一声明接口层可复用的依赖，路由函数只写注解，
    不关心会话怎么建、token 怎么解析、权限怎么查。

数据流：
    上游：app/db/session.py 的 get_db（会话生命周期：借用 -> 异常回滚 -> 关闭）；
          app/core/security.py 的 decode_token（校验 Access Token）；
          app/models/user.py 的 SysUser 及其 user_roles/role/role_permissions 关系。
    下游：app/api/v1/*.py 通过 DbSession / CurrentUser / require_permission 拿到会话与身份。
"""
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.enums import UserStatus
from app.models.user import SysUser

# 路由里写 db: DbSession 即可获得一个请求级 Session
DbSession = Annotated[Session, Depends(get_db)]

# auto_error=False：缺少 Authorization 头时不抛 FastAPI 默认错误，统一走业务异常
bearer = HTTPBearer(auto_error=False)


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> SysUser:
    """从 Authorization: Bearer <token> 解析出当前用户，并校验其状态。

    数据流：请求头 -> decode_token（app/core/security.py）-> sub 用户主键
            -> db.get(SysUser) -> 校验未删除、未禁用 -> 返回 SysUser。
    """
    if credentials is None:
        raise UnauthorizedError("缺少认证信息")
    payload = decode_token(credentials.credentials)
    user = db.get(SysUser, int(payload["sub"]))
    if user is None or user.deleted_at is not None:
        raise UnauthorizedError("用户不存在")
    if user.status != UserStatus.ACTIVE:
        raise ForbiddenError("账号已被禁用")
    return user


# 路由里写 current_user: CurrentUser 即可拿到已认证的用户对象
CurrentUser = Annotated[SysUser, Depends(get_current_user)]


def require_permission(code: str):
    """生成"必须有某权限"的依赖，用法：dependencies=[require_permission("admin:ping")]。

    数据流：CurrentUser（含 user_roles/role/role_permissions 预加载）
            -> 收集启用角色 + 启用权限的 permission_code
            -> 比对 code，不匹配抛 403。
    """

    def checker(user: CurrentUser) -> SysUser:
        granted = {
            rp.permission.permission_code
            for ur in user.user_roles
            for rp in ur.role.role_permissions
            if rp.role.status == 1 and rp.permission.status == 1
        }
        if code not in granted:
            raise ForbiddenError(f"缺少权限：{code}")
        return user

    return Depends(checker)
