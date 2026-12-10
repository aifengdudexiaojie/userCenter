"""角色-权限关联模型：`sys_role_permission` 表。

本文件职责：
    记录"哪个角色被授予了哪个权限"，以及授权操作人。
    权限最终通过「用户 -> 角色 -> 权限」三段关系生效。

数据流：
    上游：app/models/role.py 与 app/models/permission.py 定义被关联的两端；
          app/models/base.py 提供主键与创建时间。
    下游：app/repositories/role_repo.py 维护授权关系；
          app/api/deps.py 的 require_permission 读取 permission_code；
          alembic/env.py 导入本模型生成迁移。
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base import CreatedAtMixin, PKMixin

if TYPE_CHECKING:
    from app.models.permission import SysPermission
    from app.models.role import SysRole


class SysRolePermission(PKMixin, CreatedAtMixin, Base):
    """角色与权限的授权记录。"""

    __tablename__ = "sys_role_permission"

    # 角色ID（角色删除时级联删除其授权）
    role_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_role.id", ondelete="CASCADE"),
        nullable=False
    )

    # 权限ID（权限点删除时级联删除授权）
    permission_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_permission.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # 授权操作人（管理员注销后保留记录，置空）
    created_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # ORM关系：关联角色
    role: Mapped[SysRole] = relationship(
        "SysRole",
        back_populates="role_permissions"
    )

    # ORM关系：关联权限
    permission: Mapped[SysPermission] = relationship(
        "SysPermission",
        back_populates="role_permissions"
    )

    # 数据库约束：同一角色同一权限只允许一条
    __table_args__ = (
        UniqueConstraint(
            "role_id",
            "permission_id"
        ),
    )
