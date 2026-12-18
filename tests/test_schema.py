"""模型结构回归测试：把 Phase 3 的约束/索引结论固化成断言。

本文件职责：
    替代原先只打印不判断的 app/test_models.py 与 app/test_relationships.py。
    改模型后若表数、列数、关键索引、CHECK、外键行为被误改，这里会先失败。

数据流：
    上游：app/db/base.py 的 Base 与 app/models/*.py 的映射定义。
    下游：无（纯内存断言，不连数据库）。
"""
from sqlalchemy import CheckConstraint, UniqueConstraint

import app.models  # noqa: F401  确保六张表都注册进 Base.metadata
from app.db.base import Base


def test_table_names() -> None:
    assert set(Base.metadata.tables) == {
        "sys_user",
        "sys_role",
        "sys_permission",
        "sys_user_role",
        "sys_role_permission",
        "sys_user_session",
    }


def test_column_counts() -> None:
    counts = {t.name: len(t.columns) for t in Base.metadata.tables.values()}
    assert counts == {
        "sys_user": 14,
        "sys_role": 10,
        "sys_permission": 8,
        "sys_user_role": 5,
        "sys_role_permission": 5,
        "sys_user_session": 12,
    }


def test_partial_unique_indexes() -> None:
    names = {i.name for t in Base.metadata.tables.values() for i in t.indexes}
    assert {
        "uq_sys_user_username_active",
        "uq_sys_user_email_active",
        "uq_sys_user_phone_active",
        "uq_sys_role_role_code_active",
    } <= names


def test_status_check_constraints() -> None:
    checks = {
        c.name
        for t in Base.metadata.tables.values()
        for c in t.constraints
        if isinstance(c, CheckConstraint)
    }
    assert {
        "ck_sys_user_status",
        "ck_sys_role_status",
        "ck_sys_permission_status",
        "ck_sys_user_session_status",
    } <= checks


def test_permission_module_type_unique() -> None:
    uniques = {
        c.name
        for t in Base.metadata.tables.values()
        for c in t.constraints
        if isinstance(c, UniqueConstraint)
    }
    assert "uq_sys_permission_module_permission_type" in uniques


def test_foreign_key_ondelete() -> None:
    fks = {
        f"{t.name}.{fk.parent.name}": fk.constraint.ondelete
        for t in Base.metadata.tables.values()
        for fk in t.foreign_keys
    }
    assert fks["sys_user_role.user_id"] == "CASCADE"
    assert fks["sys_user_role.role_id"] == "RESTRICT"
    assert fks["sys_user_role.created_by"] == "SET NULL"
    assert fks["sys_role_permission.permission_id"] == "CASCADE"
    assert fks["sys_user_session.user_id"] == "CASCADE"
