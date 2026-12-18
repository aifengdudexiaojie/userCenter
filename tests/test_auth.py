"""认证与权限流程回归测试。

本文件职责：
    覆盖 Phase 6 的关键行为：登录、令牌轮换、登出吊销、无 token 401、
    禁用用户 403、权限不足 403、授权后 200。

数据流：
    上游：tests/conftest.py 的 db / client 夹具。
    下游：app/api/v1/auth.py、app/api/v1/users.py、app/api/v1/admin.py
          -> app/services/*.py -> app/repositories/*.py -> 测试库。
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


def _make_user(db, username: str = "alice", password: str = "demo1234") -> SysUser:
    user = SysUser(username=username, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    return user


def _login(client, username: str = "alice", password: str = "demo1234") -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_login_and_refresh_rotation(client, db) -> None:
    _make_user(db)
    tokens = _login(client)

    # 旧 refresh token 刷新一次成功
    first = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert first.status_code == 200
    # 再用同一个旧 token 刷新必须失败（已轮换）
    second = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert second.status_code == 401


def test_logout_revokes_refresh_token(client, db) -> None:
    _make_user(db)
    tokens = _login(client)
    assert client.post(
        "/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}
    ).status_code == 200
    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    ).status_code == 401


def test_wrong_password_returns_401(client, db) -> None:
    _make_user(db)
    resp = client.post(
        "/api/v1/auth/login", json={"username": "alice", "password": "wrong"}
    )
    assert resp.status_code == 401


def test_users_requires_token(client, db) -> None:
    _make_user(db)
    assert client.get("/api/v1/users").status_code == 401

    tokens = _login(client)
    resp = client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    assert resp.status_code == 200


def test_disabled_user_returns_403(client, db) -> None:
    user = _make_user(db)
    tokens = _login(client)
    user.status = 0
    db.commit()
    resp = client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    assert resp.status_code == 403


def test_permission_guard(client, db) -> None:
    user = _make_user(db)
    tokens = _login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # 未授权 -> 403
    assert client.get("/api/v1/admin/ping", headers=headers).status_code == 403

    # 建角色、权限并授权
    role = SysRole(role_code="admin", role_name="管理员")
    perm = SysPermission(
        permission_code="admin:ping",
        permission_name="探针",
        module="admin",
        permission_type="operate",
    )
    db.add_all([role, perm])
    db.flush()
    db.add_all(
        [
            SysRolePermission(role_id=role.id, permission_id=perm.id),
            SysUserRole(user_id=user.id, role_id=role.id),
        ]
    )
    db.commit()

    # 测试里所有请求共用同一个 Session，identity map 会缓存第一次 403 时加载的
    # user_roles=[]；生产环境每个请求是新 Session，所以这里手动过期以便重新加载。
    db.expire_all()

    # 已授权 -> 200
    resp = client.get("/api/v1/admin/ping", headers=headers)
    assert resp.status_code == 200, resp.text

    # 会话里确认权限记录存在
    assert db.scalar(
        select(SysRolePermission).where(
            SysRolePermission.role_id == role.id,
            SysRolePermission.permission_id == perm.id,
        )
    ) is not None
