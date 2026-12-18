"""只读导出 ORM 元数据，用于改造前后等价性对比。

用法（项目根目录）：
    .\\.venv\\Scripts\\python.exe scripts\\schema_snapshot.py > backup\\schema_before.txt
输出纯 ASCII，按名称排序，避免控制台编码与列顺序造成噪声。

用于检查当前项目中所有的定义的数据库表 并将表结构、字段、约束和索引打印出来
不涉及数据库 仅检查SQLAlchemy ORM模型定义结构
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: E402,F401  确保所有表已注册
from app.db.base import Base  # noqa: E402


def yes_no(value: bool) -> str:
    return "YES" if value else "NO"


def main() -> None:
    for table in sorted(Base.metadata.tables.values(), key=lambda t: t.name):
        print(f"TABLE {table.name} columns={len(table.columns)}")
        for col in sorted(table.columns, key=lambda c: c.name):
            default = "-" if col.server_default is None else str(col.server_default.arg)
            print(
                f"  COL {col.name} type={col.type} "
                f"nullable={yes_no(col.nullable)} default={default}"
            )
        for con in sorted(table.constraints, key=lambda c: (type(c).__name__, c.name or "")):
            cols = getattr(con, "columns", None)
            cols_text = ",".join(c.name for c in cols) if cols else "-"
            print(
                f"  CON {type(con).__name__} name={con.name or '-'} "
                f"cols={cols_text} expr={getattr(con, 'sqltext', '-')}"
            )
        for idx in sorted(table.indexes, key=lambda i: i.name or ""):
            where = idx.dialect_options["postgresql"].get("where")
            print(
                f"  IDX {idx.name} unique={yes_no(idx.unique)} "
                f"cols={','.join(c.name for c in idx.columns)} "
                f"where={where if where is not None else '-'}"
            )


if __name__ == "__main__":
    main()