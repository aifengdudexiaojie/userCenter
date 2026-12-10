"""登录会话模型：`sys_user_session` 表。

本文件职责：
    保存 Refresh Token 的哈希、设备信息与有效期，支撑「多端登录」「刷新令牌轮换」
    「主动踢下线」三件事。表里只存 token 哈希，明文 token 永远不落库。

数据流：
    上游：app/models/user.py 定义会话所属用户；app/models/base.py 提供创建时间与状态。
    下游：app/services/auth_service.py 在登录/刷新/登出时读写本表；
          app/api/deps.py 校验当前用户时检查会话是否被吊销；
          alembic/env.py 导入本模型生成迁移。
"""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
)
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base import CreatedAtMixin, StatusMixin

if TYPE_CHECKING:
    from app.models.user import SysUser


class SysUserSession(CreatedAtMixin, StatusMixin, Base):
    """一次登录产生的会话（一个用户可有多条）。"""

    __tablename__ = "sys_user_session"

    # 主键：UUID（由应用侧生成，避免会话 ID 可被枚举）
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    # 用户ID（用户注销时会话一并删除）
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sys_user.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Refresh Token哈希值（只存哈希，防止拖库后直接冒用）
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

    # 过期时间（过期会话由清理任务批量删除）
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    # 最后活动时间
    last_active_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # 撤销时间（登出或轮换时写入）
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # ORM关系：所属用户
    user: Mapped[SysUser] = relationship(
        "SysUser",
        back_populates="sessions"
    )

    # 数据库约束：状态取值 0 已撤销 / 1 有效
    __table_args__ = (
        CheckConstraint("status IN (0, 1)", name="status"),
    )
