
from __future__ import annotations

from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    String,
    SmallInteger,
    DateTime,
    text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

if TYPE_CHECKING:
    from app.models.user_role import SysUserRole
    from app.models.user_session import SysUserSession


class SysUser(Base):
    __tablename__ = "sys_user"

    # 主键
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # 账号信息
    username: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True
    )

    email: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        unique=True
    )

    phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        unique=True
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # 个人资料
    nickname: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    real_name: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    avatar: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    # 用户状态：1启用，0禁用
    status: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=1,
        server_default=text("1")
    )

    # 最后登录信息
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    last_login_ip: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True
    )

    # 时间信息
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now()
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # ORM关系：用户拥有的角色关联记录
    user_roles: Mapped[list["SysUserRole"]] = relationship(
        "SysUserRole",
        foreign_keys="SysUserRole.user_id",
        back_populates="user"
    )

    # ORM关系：用户登录会话
    sessions: Mapped[list["SysUserSession"]] = relationship(
        "SysUserSession",
        back_populates="user"
    )
