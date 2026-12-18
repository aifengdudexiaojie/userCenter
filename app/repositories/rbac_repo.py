"""RBAC 相关仓储：角色、权限以及两张授权关系表。

本文件职责：
    把角色/权限的查询与"整表替换授权"的 SQL 收在这里，
    服务层只表达业务规则（查重、校验存在性、提交事务）。

数据流：
    上游：app/models/role.py、permission.py、user_role.py、role_permission.py；
          app/repositories/base.py 提供通用查询。
    下游：app/services/rbac_service.py 调用这些方法。
"""
from sqlalchemy import delete, select

from app.models import SysPermission, SysRole, SysRolePermission, SysUserRole
from app.repositories.base import BaseRepository


class RoleRepository(BaseRepository[SysRole]):
    """sys_role 的查询集合。"""

    model = SysRole

    def get_by_code(self, role_code: str) -> SysRole | None:
        stmt = select(SysRole).where(
            SysRole.role_code == role_code,
            SysRole.deleted_at.is_(None),
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_active(self, role_id: int) -> SysRole | None:
        role = self.get(role_id)
        if role is None or role.status != 1:
            return None
        return role


class PermissionRepository(BaseRepository[SysPermission]):
    """sys_permission 的查询集合。"""

    model = SysPermission

    def get_by_code(self, permission_code: str) -> SysPermission | None:
        stmt = select(SysPermission).where(
            SysPermission.permission_code == permission_code
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_module_type(self, module: str, permission_type: str) -> SysPermission | None:
        """对应表的唯一约束 (module, permission_type)。"""
        stmt = select(SysPermission).where(
            SysPermission.module == module,
            SysPermission.permission_type == permission_type,
        )
        return self.db.execute(stmt).scalar_one_or_none()


class RolePermissionRepository(BaseRepository[SysRolePermission]):
    """sys_role_permission 的查询与替换。"""

    model = SysRolePermission

    def list_for_role(self, role_id: int) -> list[SysRolePermission]:
        stmt = select(SysRolePermission).where(SysRolePermission.role_id == role_id)
        return list(self.db.execute(stmt).scalars())

    def replace_for_role(self, role_id: int, permission_ids: list[int]) -> None:
        """整表替换：先删该角色的授权，再插入新的授权（不提交，由服务层提交）。"""
        self.db.execute(delete(SysRolePermission).where(SysRolePermission.role_id == role_id))
        for permission_id in permission_ids:
            self.db.add(SysRolePermission(role_id=role_id, permission_id=permission_id))


class UserRoleRepository(BaseRepository[SysUserRole]):
    """sys_user_role 的查询与替换。"""

    model = SysUserRole

    def list_for_user(self, user_id: int) -> list[SysUserRole]:
        stmt = select(SysUserRole).where(SysUserRole.user_id == user_id)
        return list(self.db.execute(stmt).scalars())

    def replace_for_user(self, user_id: int, role_ids: list[int]) -> None:
        """整表替换：先删该用户的角色分配，再插入新的分配（不提交，由服务层提交）。"""
        self.db.execute(delete(SysUserRole).where(SysUserRole.user_id == user_id))
        for role_id in role_ids:
            self.db.add(SysUserRole(user_id=user_id, role_id=role_id))
