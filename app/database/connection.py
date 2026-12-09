from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

"""
数据库连接配置
engine 用于数据库链接
Base 为orm模型基类
SessionLocal 为数据库会话工厂 用于实现数据库具体的增删改查操作
"""

# 数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    echo=True,
    pool_pre_ping=True
)


# 数据库模型基类
class Base(DeclarativeBase):
    pass


# 数据库会话工厂
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()        
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

# # 测试数据库连接
# if __name__ == "__main__":
#     try:
#         with engine.connect() as connection:
#            result = connection.execute(
#                text("SELECT current_database(), current_user, inet_server_port()")
#             )

#         db_name, db_user, db_port = result.fetchone()

#         print("数据库名称：", db_name)
#         print("数据库用户：", db_user)
#         print("数据库端口：", db_port)

#     except Exception as e:
#         print("数据库连接失败！")
#         print("错误信息：", e)

#     finally:
#         engine.dispose()