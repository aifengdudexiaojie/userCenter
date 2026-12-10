"""权限模型：`sys_permission` 表。

本文件职责：
    定义权限点（模块 + 类型）与角色授权关系的反向引用。
    权限只描述"能做什么"，不判断"谁能做"——后者由角色关联决定。

数据流：
    上游：app/db/base.py 提供 Base；app/models/base.py 提供公共字段 Mixin。
    下游：app/repositories/role_repo.py 读取权限；
          app/api/deps.py 的 require_permission 通过角色 -> 权限取出 permission_code；
          alembic/env.py 导入本模型生成迁移。
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base import CreatedAtMixin, PKMixin, StatusMixin

if TYPE_CHECKING:
    from app.models.role_permission import SysRolePermission


class SysPermission(PKMixin, CreatedAtMixin, StatusMixin, Base):
    """权限点：模块 × 类型的原子权限。"""

    __tablename__ = "sys_permission"

    # 权限编码
    permission_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True
    )

    # 权限名称
    permission_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    # 所属模块
    module: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    # 权限类型：view、query、operate
    permission_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    # 权限描述
    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    # ORM关系：拥有该权限的角色关联记录
    role_permissions: Mapped[list[SysRolePermission]] = relationship(
        "SysRolePermission",
        back_populates="permission",
        passive_deletes=True,
    )

    # 数据库约束：类型取值、模块×类型唯一、状态取值
    __table_args__ = (
        CheckConstraint("permission_type IN ('view', 'query', 'operate')", name="permission_type"),
        UniqueConstraint("module", "permission_type"),
        CheckConstraint("status IN (0, 1)", name="status"),
    )
