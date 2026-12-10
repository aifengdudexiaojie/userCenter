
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

from app.db.base import Base
from app.models.base import CreatedAtMixin, PKMixin

if TYPE_CHECKING:
    from app.models.user import SysUser
    from app.models.role import SysRole


class SysUserRole(PKMixin, CreatedAtMixin, Base):
    __tablename__ = "sys_user_role"

    # 主键
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # 用户ID
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id"),
        nullable=False
    )

    # 角色ID
    role_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_role.id"),
        nullable=False
    )

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    # 分配角色的管理员ID
    created_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id"),
        nullable=True
    )

    # ORM关系：关联用户
    user: Mapped["SysUser"] = relationship(
        "SysUser",
        foreign_keys=[user_id],
        back_populates="user_roles"
    )

    # ORM关系：关联角色
    role: Mapped["SysRole"] = relationship(
        "SysRole",
        foreign_keys=[role_id],
        back_populates="user_roles"
    )

    # 数据库约束
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "role_id"
        ),
    )
