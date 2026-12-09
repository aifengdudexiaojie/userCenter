from app.database.connection import Base
from app.models import (
    SysUser,
    SysRole,
    SysPermission,
    SysUserRole,
    SysRolePermission,
    SysUserSession
)

print("ORM 模型加载成功！")
print("-" * 40)

for table_name, table in Base.metadata.tables.items():
    print(f"表名：{table_name}")

    for column in table.columns:
        print(
            f"  字段：{column.name:<20}"
            f"类型：{str(column.type):<20}"
            f"可为空：{column.nullable}"
        )

    print("-" * 40)

print("当前 ORM 表数量：", len(Base.metadata.tables))