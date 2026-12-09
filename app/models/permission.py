
from __future__ import annotations

from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    String,
    SmallInteger,
    DateTime,
    CheckConstraint,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

if TYPE_CHECKING:
    from app.models.role_permission import SysRolePermission


class SysPermission(Base):
    __tablename__ = "sys_permission"

    # 主键
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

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

    # 状态：1启用，0禁用
    status: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=1,
        server_default=text("1")
    )

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    # ORM关系：拥有该权限的角色关联记录
    role_permissions: Mapped[list["SysRolePermission"]] = relationship(
        "SysRolePermission",
        back_populates="permission"
    )

    # 数据库约束
    __table_args__ = (
        CheckConstraint(
            "permission_type IN ('view', 'query', 'operate')",
            name="ck_permission_type"
        ),
        UniqueConstraint(
            "module",
            "permission_type",
            name="uk_permission_module_type"
        ),
    )
