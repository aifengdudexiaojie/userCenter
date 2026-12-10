"""角色模型：`sys_role` 表。

本文件职责：
    定义角色（岗位/身份）本身，以及角色与用户、角色与权限的两组关联。
    角色是「用户」和「权限」之间的桥梁，业务代码不直接给用户发权限。

数据流：
    上游：app/db/base.py 提供 Base；app/models/base.py 提供公共字段 Mixin。
    下游：app/repositories/role_repo.py 读取角色；
          app/models/user_role.py、app/models/role_permission.py 通过外键反查本模型；
          alembic/env.py 导入本模型生成迁移。
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Index,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base import PKMixin, SoftDeleteMixin, StatusMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.role_permission import SysRolePermission
    from app.models.user_role import SysUserRole


class SysRole(PKMixin, TimestampMixin, SoftDeleteMixin, StatusMixin, Base):
    """系统角色：角色编码唯一，支持排序与软删除。"""

    __tablename__ = "sys_role"

    # 角色编码
    role_code: Mapped[str] = mapped_column(String(50), nullable=False)

    # 角色名称
    role_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    # 角色描述
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # 角色类型
    role_type: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    # # 状态：1启用，0禁用
    # status: Mapped[int] = mapped_column(
    #     SmallInteger,
    #     nullable=False,
    #     default=1,
    #     server_default=text("1")
    # )

    # 排序
    sort_order: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=0,
        server_default=text("0")
    )

    # # 时间信息
    # created_at: Mapped[datetime] = mapped_column(
    #     DateTime(timezone=True),
    #     nullable=False,
    #     server_default=text("CURRENT_TIMESTAMP")
    # )

    # updated_at: Mapped[datetime] = mapped_column(
    #     DateTime(timezone=True),
    #     nullable=False,
    #     server_default=text("CURRENT_TIMESTAMP"),
    #     onupdate=func.now()
    # )

    # deleted_at: Mapped[datetime | None] = mapped_column(
    #     DateTime(timezone=True),
    #     nullable=True
    # )

    # ORM关系：角色对应的用户关联记录
    user_roles: Mapped[list[SysUserRole]] = relationship(
        "SysUserRole",
        back_populates="role",
        passive_deletes=True,
    )

    # ORM关系：角色对应的权限关联记录（认证时随用户一起预加载）
    role_permissions: Mapped[list[SysRolePermission]] = relationship(
        "SysRolePermission",
        back_populates="role",
        lazy="selectin",
        passive_deletes=True,
    )

    # 唯一性用「部分唯一索引」：角色软删除后编码可复用；状态限 0/1。
    __table_args__ = (
        Index(
            "uq_sys_role_role_code_active",
            "role_code",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        CheckConstraint("status IN (0, 1)", name="status"),
    )
