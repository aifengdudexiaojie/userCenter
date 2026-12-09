
from __future__ import annotations

from typing import TYPE_CHECKING
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    String,
    SmallInteger,
    DateTime,
    ForeignKey,
    Index,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

if TYPE_CHECKING:
    from app.models.user import SysUser


class SysUserSession(Base):
    __tablename__ = "sys_user_session"

    # 主键：UUID
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    # 用户ID
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id"),
        nullable=False
    )

    # Refresh Token哈希值
    refresh_token_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True
    )

    # 设备信息
    device_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    device_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    # IP地址
    ip_address: Mapped[str | None] = mapped_column(
        INET,
        nullable=True
    )

    # 浏览器或客户端信息
    user_agent: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    # 会话状态：1有效，0已撤销
    status: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=1,
        server_default=text("1")
    )

    # 过期时间
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    # 最后活动时间
    last_active_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    # 撤销时间
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # ORM关系：所属用户
    user: Mapped["SysUser"] = relationship(
        "SysUser",
        back_populates="sessions"
    )

    # 索引
    __table_args__ = (
        Index("idx_session_user_id", "user_id"),
        Index("idx_session_expires_at", "expires_at"),
    )
