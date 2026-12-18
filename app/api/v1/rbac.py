"""RBAC 管理接口：角色、权限、角色授权、用户授权。

本文件职责：
    只做三件事：接收并校验入参、调用服务、声明响应模型。
    权限校验由 app/api/deps.py 的 require_permission 完成：
    - 查询类接口需要 rbac:view
    - 变更类接口需要 rbac:manage

数据流：
    请求：HTTP -> 本文件 -> app/services/rbac_service.py
          -> app/repositories/rbac_repo.py -> app/models/* -> sys_role /
          sys_permission / sys_role_permission / sys_user_role
    响应：ORM 对象 -> app/schemas/rbac.py 的 RoleOut / PermissionOut。
"""
from typing import Annotated

from fastapi import APIRouter, status

from app.api.deps import DbSession, require_permission
from app.models import SysUser
from app.schemas.rbac import (
    PermissionCreate,
    PermissionOut,
    RoleCreate,
    RoleOut,
    RolePermissionUpdate,
    UserRoleUpdate,
)
from app.services.rbac_service import RbacService

router = APIRouter(tags=["RBAC"])

# 浏览权限（rbac:view）与管理权限（rbac:manage）
Viewer = Annotated[SysUser, require_permission("rbac:view")]
Manager = Annotated[SysUser, require_permission("rbac:manage")]


# ---------------- 角色 ----------------

@router.get("/roles", response_model=list[RoleOut])
def list_roles(db: DbSession, user: Viewer) -> list[RoleOut]:
    """列出角色。"""
    return RbacService(db).list_roles()


@router.post("/roles", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def create_role(payload: RoleCreate, db: DbSession, user: Manager) -> RoleOut:
    """创建角色。"""
    return RbacService(db).create_role(payload)


# ---------------- 权限 ----------------

@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(db: DbSession, user: Viewer) -> list[PermissionOut]:
    """列出权限点。"""
    return RbacService(db).list_permissions()


@router.post("/permissions", response_model=PermissionOut, status_code=status.HTTP_201_CREATED)
def create_permission(payload: PermissionCreate, db: DbSession, user: Manager) -> PermissionOut:
    """创建权限点（模块 + 类型唯一）。"""
    return RbacService(db).create_permission(payload)


# ---------------- 角色 -> 权限 ----------------

@router.get("/roles/{role_id}/permissions", response_model=list[PermissionOut])
def get_role_permissions(role_id: int, db: DbSession, user: Viewer) -> list[PermissionOut]:
    """查看某角色已拥有的权限。"""
    return RbacService(db).get_role_permissions(role_id)


@router.put("/roles/{role_id}/permissions", response_model=list[PermissionOut])
def set_role_permissions(
    role_id: int,
    payload: RolePermissionUpdate,
    db: DbSession,
    user: Manager,
) -> list[PermissionOut]:
    """整表替换某角色的权限。"""
    return RbacService(db).set_role_permissions(role_id, payload.permission_ids)


# ---------------- 用户 -> 角色 ----------------

@router.get("/users/{user_id}/roles", response_model=list[RoleOut])
def get_user_roles(user_id: int, db: DbSession, user: Viewer) -> list[RoleOut]:
    """查看某用户已拥有的角色。"""
    return RbacService(db).get_user_roles(user_id)


@router.put("/users/{user_id}/roles", response_model=list[RoleOut])
def set_user_roles(
    user_id: int,
    payload: UserRoleUpdate,
    db: DbSession,
    user: Manager,
) -> list[RoleOut]:
    """整表替换某用户的角色。"""
    return RbacService(db).set_user_roles(user_id, payload.role_ids)
