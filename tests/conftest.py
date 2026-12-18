"""pytest 公共夹具：测试库连接与每用例事务回滚。

本文件职责：
    1. 连接指向 userCenter_test（由 settings.DATABASE_URL 换库名派生，仓库里不写口令）；
    2. 每个用例跑在独立事务里，用例结束统一回滚，不污染测试库；
    3. 提供 client 夹具，把 FastAPI 的 get_db 换成测试会话。

数据流：
    上游：app/core/config.py 的 DATABASE_URL。
    下游：tests/test_*.py 的 db / client 夹具；
          app/db/session.py 的 get_db 被 app.dependency_overrides 替换成本文件的 db。
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import settings

# 从开发库地址派生测试库地址：只换库名，不重复写账号口令
TEST_DATABASE_URL = make_url(settings.DATABASE_URL).set(database="userCenter_test")


@pytest.fixture()
def db():
    """外层事务 + savepoint：用例里的 commit 只提交 savepoint，最后整体回滚。"""
    engine = create_engine(TEST_DATABASE_URL, echo=False)
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()


@pytest.fixture()
def client(db):
    """接口测试客户端：使用测试会话，不触碰开发库。"""
    from app.db.session import get_db
    from app.main import app

    app.dependency_overrides[get_db] = lambda: db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
