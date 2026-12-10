"""模型包入口：集中导出六张表模型与状态枚举。

本文件职责：
    1. 对外只暴露 app.models 这一个导入点；
    2. 导入即把六张表注册进 Base.metadata —— Alembic 的 target_metadata 依赖它，
       少导入一个模型，autogenerate 就会认为那张表该被删除。

数据流：
    上游：app/models/ 下各模型文件。
    下游：alembic/env.py（生成迁移）、app/repositories/、app/services/、
          app/api/、app/scripts/schema_snapshot.py（导出表结构快照）。
"""
from app.models.enums import PermissionStatus, RoleStatus, SessionStatus, UserStatus
from app.models.permission import SysPermission
from app.models.role import SysRole
from app.models.role_permission import SysRolePermission
from app.models.user import SysUser
from app.models.user_role import SysUserRole
from app.models.user_session import SysUserSession

__all__ = [
    "SysUser",
    "SysRole",
    "SysPermission",
    "SysUserRole",
    "SysRolePermission",
    "SysUserSession",
    "PermissionStatus",
    "RoleStatus",
    "SessionStatus",
    "UserStatus",
]
