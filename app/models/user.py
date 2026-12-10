"""用户模型：`sys_user` 表。

本文件职责：
    定义系统用户表结构、软删除与状态字段，以及用户与「角色关联」「登录会话」的 ORM 关系。
    只描述数据长什么样，不写查询、不写业务规则、不提交事务。

数据流：
    上游：app/db/base.py 提供 Base；app/models/base.py 提供主键/时间/软删/状态 Mixin。
    下游：app/repositories/user_repo.py 用 SysUser 读写 sys_user 表；
          app/services/user_service.py 组装注册、查询业务；
          app/models/user_role.py、app/models/user_session.py 通过外键反查本模型；
          alembic/env.py 导入 app.models 以比对模型与数据库。
"""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base import PKMixin, SoftDeleteMixin, StatusMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.user_role import SysUserRole
    from app.models.user_session import SysUserSession


class SysUser(PKMixin, TimestampMixin, SoftDeleteMixin, StatusMixin, Base):
    """系统用户：账号凭证、个人资料、最后登录信息。"""

    __tablename__ = "sys_user"

    # 账号信息
    username: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # 密码只存哈希，明文不落库；哈希由 app/core/security.py 生成
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # 个人资料
    nickname: Mapped[str | None] = mapped_column(String(50), nullable=True)
    real_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # 最后登录信息
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)

    # ORM关系：用户拥有的角色关联记录（查询方向：用户 -> 角色）
    user_roles: Mapped[list[SysUserRole]] = relationship(
        "SysUserRole",
        foreign_keys="SysUserRole.user_id",
        back_populates="user",
        lazy="selectin",
        passive_deletes=True,
    )

    # ORM关系：用户登录会话（一个用户可多端登录）
    sessions: Mapped[list[SysUserSession]] = relationship(
        "SysUserSession",
        back_populates="user",
        lazy="selectin",
        passive_deletes=True,
    )

    # 唯一性用「部分唯一索引」：只约束未删除的行，软删除后同名账号可重新注册。
    # 这里不再用列级 unique=True，避免删除用户后用户名被永久占用。
    __table_args__ = (
        Index(
            "uq_sys_user_username_active",
            "username",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index(
            "uq_sys_user_email_active",
            "email",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index(
            "uq_sys_user_phone_active",
            "phone",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        # 状态取值约束：0 禁用 / 1 启用
        CheckConstraint("status IN (0, 1)", name="status"),
    )
