"""RBAC 管理业务：角色、权限以及授权关系。

本文件职责：
    1. 事务边界在这里（创建/授权完成后 commit）；
    2. 业务规则在这里（编码查重、被引用的角色/权限必须存在）；
    3. 不直接写 select，查询全部交给 app/repositories/rbac_repo.py。

数据流：
    上游：app/api/v1/rbac.py 传入 RoleCreate / PermissionCreate / id 列表。
    下游：app/repositories/rbac_repo.py 读写 sys_role / sys_permission /
          sys_role_permission / sys_user_role；
          app/models/rbac 相关模型落库。
"""
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import SysPermission, SysRole
from app.repositories.rbac_repo import (
    PermissionRepository,
    RolePermissionRepository,
    RoleRepository,
    UserRoleRepository,
)
from app.repositories.user_repo import UserRepository
from app.schemas.rbac import PermissionCreate, RoleCreate


class RbacService:
    """角色与权限的管理用例。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.roles = RoleRepository(db)
        self.permissions = PermissionRepository(db)
        self.role_permissions = RolePermissionRepository(db)
        self.user_roles = UserRoleRepository(db)
        self.users = UserRepository(db)

    # ---------------- 角色 ----------------

    def list_roles(self) -> list[SysRole]:
        return self.roles.list_all()

    def create_role(self, payload: RoleCreate) -> SysRole:
        if self.roles.get_by_code(payload.role_code) is not None:
            raise ConflictError("角色编码已存在")
        role = SysRole(
            role_code=payload.role_code,
            role_name=payload.role_name,
            description=payload.description,
            role_type=payload.role_type,
            sort_order=payload.sort_order,
        )
        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)
        return role

    # ---------------- 权限 ----------------

    def list_permissions(self) -> list[SysPermission]:
        return self.permissions.list_all()

    def create_permission(self, payload: PermissionCreate) -> SysPermission:
        if self.permissions.get_by_code(payload.permission_code) is not None:
            raise ConflictError("权限编码已存在")
        # 表上有唯一约束 (module, permission_type)，这里提前给出可读的 409
        if self.permissions.get_by_module_type(payload.module, payload.permission_type) is not None:
            raise ConflictError("该模块下已存在同类型权限")
        permission = SysPermission(
            permission_code=payload.permission_code,
            permission_name=payload.permission_name,
            module=payload.module,
            permission_type=payload.permission_type,
            description=payload.description,
        )
        self.db.add(permission)
        self.db.commit()
        self.db.refresh(permission)
        return permission

    # ---------------- 角色 -> 权限 ----------------

    def get_role_permissions(self, role_id: int) -> list[SysPermission]:
        if self.roles.get(role_id) is None:
            raise NotFoundError("角色不存在")
        return [rp.permission for rp in self.role_permissions.list_for_role(role_id)]

    def set_role_permissions(self, role_id: int, permission_ids: list[int]) -> list[SysPermission]:
        """整表替换某角色的权限；空列表表示清空。"""
        if self.roles.get(role_id) is None:
            raise NotFoundError("角色不存在")

        ids = sorted(set(permission_ids))
        permissions: list[SysPermission] = []
        missing: list[int] = []
        for permission_id in ids:
            permission = self.permissions.get(permission_id)
            if permission is None:
                missing.append(permission_id)
            else:
                permissions.append(permission)
        if missing:
            raise NotFoundError(f"权限不存在：{missing}")

        self.role_permissions.replace_for_role(role_id, ids)
        self.db.commit()
        return permissions

    # ---------------- 用户 -> 角色 ----------------

    def get_user_roles(self, user_id: int) -> list[SysRole]:
        if self.users.get(user_id) is None:
            raise NotFoundError("用户不存在")
        return [ur.role for ur in self.user_roles.list_for_user(user_id)]

    def set_user_roles(self, user_id: int, role_ids: list[int]) -> list[SysRole]:
        """整表替换某用户的角色；空列表表示清空。"""
        if self.users.get(user_id) is None:
            raise NotFoundError("用户不存在")

        ids = sorted(set(role_ids))
        roles: list[SysRole] = []
        missing: list[int] = []
        for role_id in ids:
            role = self.roles.get(role_id)
            if role is None:
                missing.append(role_id)
            else:
                roles.append(role)
        if missing:
            raise NotFoundError(f"角色不存在：{missing}")

        self.user_roles.replace_for_user(user_id, ids)
        self.db.commit()
        return roles
