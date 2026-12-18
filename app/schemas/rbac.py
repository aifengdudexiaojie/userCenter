"""RBAC 管理接口的出入参（角色、权限、授权关系）。

本文件职责：
    定义"创建角色/权限"的入参校验、"批量设置授权"的 id 列表，
    以及角色/权限的出参结构；不包含业务逻辑。

数据流：
    上游：HTTP 请求体由 FastAPI 按本文件校验。
    下游：app/api/v1/rbac.py 把入参交给 app/services/rbac_service.py；
          服务层返回的 ORM 对象由 RoleOut / PermissionOut 序列化。
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RoleCreate(BaseModel):
    """创建角色入参。"""

    role_code: str = Field(min_length=1, max_length=50)
    role_name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    role_type: str | None = Field(default=None, max_length=30)
    sort_order: int = 0


class RoleOut(BaseModel):
    """角色出参。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    role_code: str
    role_name: str
    description: str | None = None
    role_type: str | None = None
    status: int
    sort_order: int
    created_at: datetime


class PermissionCreate(BaseModel):
    """创建权限点入参；permission_type 只能取 view / query / operate。"""

    permission_code: str = Field(min_length=1, max_length=50)
    permission_name: str = Field(min_length=1, max_length=100)
    module: str = Field(min_length=1, max_length=50)
    permission_type: Literal["view", "query", "operate"]
    description: str | None = Field(default=None, max_length=255)


class PermissionOut(BaseModel):
    """权限点出参。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    permission_code: str
    permission_name: str
    module: str
    permission_type: str
    description: str | None = None
    status: int
    created_at: datetime


class RolePermissionUpdate(BaseModel):
    """设置角色拥有哪些权限：整表替换，传空列表即清空。"""

    permission_ids: list[int]


class UserRoleUpdate(BaseModel):
    """设置用户拥有哪些角色：整表替换，传空列表即清空。"""

    role_ids: list[int]
