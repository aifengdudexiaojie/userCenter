"""数据库模型基类与约束命名约定。

本文件职责：
    提供所有 ORM 模型共用的 Base 与统一的约束/索引命名规则。
    只依赖 SQLAlchemy，不读配置、不建 engine —— 因此导入模型不需要 .env。

数据流：
    上游：SQLAlchemy 的 DeclarativeBase / MetaData。
    下游：app/models/*.py 继承 Base；app/db/session.py 不参与本文件；
          alembic/env.py 通过 Base.metadata 拿到全部表定义。
"""
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# 统一约束命名：以后 autogenerate 生成的迁移可读、可回滚
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)