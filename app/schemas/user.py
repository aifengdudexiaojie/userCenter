"""用户接口的请求体与响应体。

本文件职责：
    定义"注册用户要传什么"和"用户信息能对外露出什么"。
    UserOut 刻意不包含 password_hash —— 数据库里的哈希永远不出接口。

数据流：
    上游：HTTP 请求体由 FastAPI 按 UserCreate 校验。
    下游：app/api/v1/users.py 把 UserCreate 交给 app/services/user_service.py；
          服务层返回的 SysUser（app/models/user.py）由 UserOut 序列化成 JSON。
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    """创建用户的入参。密码在此处是明文，进入服务层后立刻转哈希。"""

    username: str = Field(min_length=3, max_length=50)
    # bcrypt 对超过 72 字节的输入会截断，这里直接限制上限
    password: str = Field(min_length=8, max_length=72)
    email: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=20)
    nickname: str | None = Field(default=None, max_length=50)


class UserOut(BaseModel):
    """用户出参：只暴露可公开字段。"""

    # from_attributes=True 允许直接把 ORM 对象交给本模型序列化
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None = None
    phone: str | None = None
    nickname: str | None = None
    status: int
    created_at: datetime
