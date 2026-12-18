"""认证接口出入参。

本文件职责：
    定义登录、刷新、登出要传什么，以及令牌响应长什么样。
    与 ORM 解耦，避免把 sys_user_session 实体直接暴露给前端。

数据流：
    上游：HTTP 请求体由 FastAPI 按本文件校验。
    下游：app/api/v1/auth.py 把入参交给 app/services/auth_service.py；
          服务层返回的 dict 由 TokenOut 序列化成 JSON。
"""
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录入参。"""

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=1, max_length=72)


class RefreshRequest(BaseModel):
    """刷新令牌入参。"""

    refresh_token: str = Field(min_length=10)


class LogoutRequest(BaseModel):
    """登出入参：交出 refresh token 即可吊销对应会话。"""

    refresh_token: str = Field(min_length=10)


class TokenOut(BaseModel):
    """登录/刷新成功的响应。"""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
