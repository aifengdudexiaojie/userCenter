"""RBAC 管理接口回归测试。

本文件职责：
    覆盖角色/权限创建、角色授权、用户授权，以及 rbac:view / rbac:manage 权限守卫。

数据流：
    上游：tests/conftest.py 的 db / client 夹具。
    下游：app/api/v1/rbac.py -> app/services/rbac_service.py
          -> app/repositories/rbac_repo.py -> 测试库。
"""
from sqlalchemy import select

from app.core.security import hash_password
from app.models import (
    SysPermission,
    SysRole,
    SysRolePermission,
    SysUser,
    SysUserRole,
)


def _setup_admin(db):
    """建一个拥有 rbac:view + rbac:manage 的管理员账号。"""
    user = SysUser(username="admin", password_hash=hash_password("demo1234"))
    role = SysRole(role_code="admin", role_name="管理员")
    view = SysPermission(
        permission_code="rbac:view", permission_name="查看", module="rbac", permission_type="view"
    )
    manage = SysPermission(
        permission_code="rbac:manage",
        permission_name="管理",
        module="rbac",
        permission_type="operate",
    )
    db.add_all([user, role, view, manage])
    db.flush()
    db.add_all(
        [
            SysRolePermission(role_id=role.id, permission_id=view.id),
            SysRolePermission(role_id=role.id, permission_id=manage.id),
            SysUserRole(user_id=user.id, role_id=role.id),
        ]
    )
    db.commit()
    return user, role


def _auth_headers(client, username: str = "admin") -> dict:
    resp = client.post(
        "/api/v1/auth/login", json={"username": username, "password": "demo1234"}
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_rbac_requires_permission(client, db) -> None:
    # 未登录 -> 401
    assert client.get("/api/v1/roles").status_code == 401

    # 登录但没有任何权限 -> 403
    plain = SysUser(username="plain", password_hash=hash_password("demo1234"))
    db.add(plain)
    db.commit()
    headers = _auth_headers(client, "plain")
    assert client.get("/api/v1/roles", headers=headers).status_code == 403


def test_rbac_flow(client, db) -> None:
    _setup_admin(db)
    headers = _auth_headers(client)

    # 角色/权限列表
    assert client.get("/api/v1/roles", headers=headers).status_code == 200
    assert client.get("/api/v1/permissions", headers=headers).status_code == 200

    # 创建角色
    resp = client.post(
        "/api/v1/roles",
        headers=headers,
        json={"role_code": "editor", "role_name": "编辑"},
    )
    assert resp.status_code == 201, resp.text
    role_id = resp.json()["id"]

    # 创建权限
    resp = client.post(
        "/api/v1/permissions",
        headers=headers,
        json={
            "permission_code": "article:view",
            "permission_name": "查看文章",
            "module": "article",
            "permission_type": "view",
        },
    )
    assert resp.status_code == 201, resp.text
    perm_id = resp.json()["id"]

    # 重复编码 -> 409
    assert client.post(
        "/api/v1/roles", headers=headers, json={"role_code": "editor", "role_name": "编辑2"}
    ).status_code == 409

    # 角色授权（整表替换）
    resp = client.put(
        f"/api/v1/roles/{role_id}/permissions",
        headers=headers,
        json={"permission_ids": [perm_id]},
    )
    assert resp.status_code == 200, resp.text
    assert [p["permission_code"] for p in resp.json()] == ["article:view"]

    # 用户授权：把 editor 角色给 plain 用户
    plain = db.scalar(select(SysUser).where(SysUser.username == "plain"))
    if plain is None:
        plain = SysUser(username="plain", password_hash=hash_password("demo1234"))
        db.add(plain)
        db.commit()
    resp = client.put(
        f"/api/v1/users/{plain.id}/roles",
        headers=headers,
        json={"role_ids": [role_id]},
    )
    assert resp.status_code == 200, resp.text
    assert [r["role_code"] for r in resp.json()] == ["editor"]

    # 查询已授权角色
    resp = client.get(f"/api/v1/users/{plain.id}/roles", headers=headers)
    assert resp.status_code == 200
    assert [r["role_code"] for r in resp.json()] == ["editor"]

    # 清空授权
    resp = client.put(
        f"/api/v1/roles/{role_id}/permissions", headers=headers, json={"permission_ids": []}
    )
    assert resp.status_code == 200
    assert resp.json() == []
