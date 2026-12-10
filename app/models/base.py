"""模型公共字段 Mixin。

本文件职责：
    收敛六张表重复出现的主键、创建/更新时间、软删除、状态列。
    改一次这里，所有继承它的模型一起生效；模型文件里不再重复定义这些列。

数据流：
    上游：app/db/base.py 提供 Base 与统一约束命名。
    下游：app/models/user.py、role.py、permission.py、user_role.py、
          role_permission.py、user_session.py 继承这些 Mixin 组成各自的表。
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, SmallInteger, func, text
from sqlalchemy.orm import Mapped, mapped_column


class PKMixin:
    """主键：BIGINT 自增。"""

    # 主键
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)


class CreatedAtMixin:
    """创建时间：由数据库默认值兜底，ORM 侧不用手填。"""

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class TimestampMixin(CreatedAtMixin):
    """创建 + 更新时间；updated_at 在 ORM 更新时自动刷新。"""

    # 更新时间（onupdate 只在经 ORM 更新时生效，直连 SQL 不会自动改）
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )


class SoftDeleteMixin:
    """软删除：置 deleted_at 而不物理删除，配合部分唯一索引实现"删了可重建"。"""

    # 删除时间（NULL 表示未删除）
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class StatusMixin:
    """启用状态：1 启用，0 禁用（业务含义由各模型注释说明）。"""

    # 状态：1启用，0禁用
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default=text("1")
    )
