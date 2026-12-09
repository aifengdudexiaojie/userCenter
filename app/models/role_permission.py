
from __future__ import annotations

from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

if TYPE_CHECKING:
    from app.models.role import SysRole
    from app.models.permission import SysPermission


class SysRolePermission(Base):
    __tablename__ = "sys_role_permission"

    # 主键
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # 角色ID
    role_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_role.id"),
        nullable=False
    )

    # 权限ID
    permission_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_permission.id"),
        nullable=False
    )

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    # 授权操作人
    created_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id"),
        nullable=True
    )

    # ORM关系：关联角色
    role: Mapped["SysRole"] = relationship(
        "SysRole",
        back_populates="role_permissions"
    )

    # ORM关系：关联权限
    permission: Mapped["SysPermission"] = relationship(
        "SysPermission",
        back_populates="role_permissions"
    )

    # 数据库约束
    __table_args__ = (
        UniqueConstraint(
            "role_id",
            "permission_id",
            name="uk_role_permission"
        ),
    )
