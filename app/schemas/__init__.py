"""接口出入参（DTO）包：约束"什么东西可以进、什么东西可以出"。

本文件职责：
    作为包的入口，只做导出；具体模型见 common.py / user.py / auth.py。

数据流：
    上游：无。
    下游：app/api/v1/*.py 用它们声明请求体与响应体；
          app/services/*.py 接收 UserCreate、返回 ORM 对象再由 UserOut 序列化。
"""
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshRequest, TokenOut
from app.schemas.common import Message
from app.schemas.rbac import (
    PermissionCreate,
    PermissionOut,
    RoleCreate,
    RoleOut,
    RolePermissionUpdate,
    UserRoleUpdate,
)
from app.schemas.user import UserCreate, UserOut

__all__ = [
    "LoginRequest",
    "LogoutRequest",
    "Message",
    "PermissionCreate",
    "PermissionOut",
    "RefreshRequest",
    "RoleCreate",
    "RoleOut",
    "RolePermissionUpdate",
    "TokenOut",
    "UserCreate",
    "UserOut",
    "UserRoleUpdate",
]
