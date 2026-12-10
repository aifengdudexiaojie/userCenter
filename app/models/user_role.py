"""用户-角色关联模型：`sys_user_role` 表。

本文件职责：
    用「关联对象」而不是纯中间表，记录"谁在什么时候把哪个角色分配给了谁"。
    额外字段（created_by）用于审计，唯一约束保证同一用户不会重复拿到同一角色。

数据流：
    上游：app/models/user.py 与 app/models/role.py 定义被关联的两端；
          app/models/base.py 提供主键与创建时间。
    下游：app/repositories/role_repo.py 维护分配关系；
          app/api/deps.py 的 require_permission 沿 user -> user_roles 读取权限；
          alembic/env.py 导入本模型生成迁移。
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base import CreatedAtMixin, PKMixin

if TYPE_CHECKING:
    from app.models.role import SysRole
    from app.models.user import SysUser


class SysUserRole(PKMixin, CreatedAtMixin, Base):
    """用户与角色的分配记录。"""

    __tablename__ = "sys_user_role"

    # 用户ID（用户注销时级联删除其角色分配）
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id", ondelete="CASCADE"),
        nullable=False
    )

    # 角色ID（角色仍被分配时禁止删除，避免出现孤立授权）
    role_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_role.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    # 分配角色的管理员ID（管理员注销后保留记录，置空）
    created_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # ORM关系：关联用户
    user: Mapped[SysUser] = relationship(
        "SysUser",
        foreign_keys=[user_id],
        back_populates="user_roles"
    )

    # ORM关系：关联角色
    role: Mapped[SysRole] = relationship(
        "SysRole",
        foreign_keys=[role_id],
        back_populates="user_roles"
    )

    # 数据库约束：同一用户同一角色只允许一条
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "role_id"
        ),
    )
