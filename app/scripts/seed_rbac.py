"""可重复执行的 RBAC 初始化脚本（幂等）。

本文件职责：
    1. 确保存在三个权限点：admin:ping、rbac:view、rbac:manage；
    2. 确保存在 admin 角色，并把这三个权限授予它；
    3. 如果存在 alice 用户，把 admin 角色授予 alice。
    用于开发/测试环境快速获得"能进 RBAC 管理界面"的账号。

数据流：
    上游：app/db/session.py（读取 .env 的 DATABASE_URL）。
    下游：app/models/role.py、permission.py、role_permission.py、user_role.py。

用法（项目根目录）：
    .\\.venv\\Scripts\\python.exe app\\scripts\\seed_rbac.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    SysPermission,
    SysRole,
    SysRolePermission,
    SysUser,
    SysUserRole,
)

# (权限编码, 名称, 模块, 类型)
PERMISSIONS = [
    ("admin:ping", "探针接口", "admin", "operate"),
    ("rbac:view", "查看角色与权限", "rbac", "view"),
    ("rbac:manage", "管理角色与权限", "rbac", "operate"),
]


def main() -> None:
    db = SessionLocal()
    try:
        permissions = []
        for code, name, module, permission_type in PERMISSIONS:
            permission = db.scalar(
                select(SysPermission).where(SysPermission.permission_code == code)
            )
            if permission is None:
                permission = SysPermission(
                    permission_code=code,
                    permission_name=name,
                    module=module,
                    permission_type=permission_type,
                )
                db.add(permission)
                db.flush()
            permissions.append(permission)

        role = db.scalar(select(SysRole).where(SysRole.role_code == "admin"))
        if role is None:
            role = SysRole(role_code="admin", role_name="管理员")
            db.add(role)
            db.flush()

        for permission in permissions:
            exists = db.scalar(
                select(SysRolePermission).where(
                    SysRolePermission.role_id == role.id,
                    SysRolePermission.permission_id == permission.id,
                )
            )
            if exists is None:
                db.add(SysRolePermission(role_id=role.id, permission_id=permission.id))

        alice = db.scalar(select(SysUser).where(SysUser.username == "alice"))
        if alice is not None:
            exists = db.scalar(
                select(SysUserRole).where(
                    SysUserRole.user_id == alice.id,
                    SysUserRole.role_id == role.id,
                )
            )
            if exists is None:
                db.add(SysUserRole(user_id=alice.id, role_id=role.id))

        db.commit()
        print(
            f"seed done: permissions={len(permissions)} role={role.role_code} "
            f"alice={'granted' if alice else 'missing'}"
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
