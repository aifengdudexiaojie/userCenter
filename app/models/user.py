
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

from app.db.base import Base
from app.models.base import PKMixin, SoftDeleteMixin, StatusMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.user_role import SysUserRole
    from app.models.user_session import SysUserSession


class SysUser(PKMixin, TimestampMixin, SoftDeleteMixin, StatusMixin, Base):
    __tablename__ = "sys_user"

    username: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    nickname: Mapped[str | None] = mapped_column(String(50), nullable=True)
    real_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)

    user_roles: Mapped[list["SysUserRole"]] = relationship(
        "SysUserRole", foreign_keys="SysUserRole.user_id", back_populates="user"
    )
    sessions: Mapped[list["SysUserSession"]] = relationship(
        "SysUserSession", back_populates="user"
    )