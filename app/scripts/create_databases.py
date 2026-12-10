"""一次性运维脚本：为开发与测试创建空数据库。

本文件职责：
    本机没有 psql / createdb 客户端，用 SQLAlchemy 以 postgres 维护库身份
    创建 userCenter_dev（开发库）与 userCenter_test（测试库）。
    库名必须带双引号，否则 PostgreSQL 会把名字折成小写，而连接串是大小写敏感的。

数据流：
    上游：app/core/config.py 的 DATABASE_URL（取其中的主机、端口、账号口令）。
    下游：无 —— 只在命令行执行一次，创建的库被 alembic 与 pytest 使用。

用法（项目根目录）：
    .\\.venv\\Scripts\\python.exe app\\scripts\\create_databases.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# 允许以 `python app/scripts/xxx.py` 直接运行：把项目根目录加入 sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.core.config import settings  # noqa: E402

# 需要存在的两个库：开发库给 alembic / 本地调试，测试库给 pytest
TARGETS = ("userCenter_dev", "userCenter_test")


def main() -> None:
    """连到 postgres 维护库，逐个创建目标库（已存在则跳过）。"""
    url = make_url(settings.DATABASE_URL)
    admin_url = url.set(database="postgres")

    engine = create_engine(admin_url)
    # CREATE DATABASE 不能在事务块里执行，这里用 AUTOCOMMIT 隔离级别
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        existing = {row[0] for row in conn.execute(text("select datname from pg_database"))}
        for name in TARGETS:
            if name in existing:
                print(f"skip {name}: 已存在")
                continue
            conn.execute(text(f'CREATE DATABASE "{name}" ENCODING \'UTF8\' TEMPLATE template0'))
            print(f"created {name}")
    engine.dispose()


if __name__ == "__main__":
    main()
