
from __future__ import annotations

from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    String,
    SmallInteger,
    DateTime,
    Text,
    text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base import PKMixin, SoftDeleteMixin, StatusMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.user_role import SysUserRole
    from app.models.role_permission import SysRolePermission


class SysRole(PKMixin, TimestampMixin, SoftDeleteMixin, StatusMixin, Base):
    __tablename__ = "sys_role"



    # 角色编码
    role_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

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
    user_roles: Mapped[list["SysUserRole"]] = relationship(
        "SysUserRole",
        back_populates="role"
    )

    # ORM关系：角色对应的权限关联记录
    role_permissions: Mapped[list["SysRolePermission"]] = relationship(
        "SysRolePermission",
        back_populates="role"
    )
