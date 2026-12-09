
from sqlalchemy.orm import configure_mappers

from app.database.connection import Base
import app.models

# 配置所有ORM关系
configure_mappers()

print("ORM关系映射成功！")

print("\n已注册的数据表：")

for table_name in Base.metadata.tables:
    print(table_name)

print("\n已配置的模型关系：")

for mapper in Base.registry.mappers:
    print(f"\n模型：{mapper.class_.__name__}")

    for relationship in mapper.relationships:
        print(
            f"  {relationship.key} -> "
            f"{relationship.mapper.class_.__name__}"
        )
