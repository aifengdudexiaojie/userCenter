"""数据库连接与会话工厂。

本文件职责：
    创建 engine 与 SessionLocal，并提供 FastAPI 依赖 get_db。
    只负责"借出会话、出错回滚、用完关闭"，不提交事务。

数据流：
    上游：app/core/config.py 的 settings（DATABASE_URL / SQL_ECHO）。
    下游：app/api/deps.py 把 get_db 包装成 Depends 注入；
          app/repositories/*.py 接收 Session 执行查询；
          app/services/*.py 在业务边界调用 commit()。
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.SQL_ECHO,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """只负责会话生命周期；提交由 service 层负责。"""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()