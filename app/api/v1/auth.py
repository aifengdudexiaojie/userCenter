"""认证接口：注册、登录、刷新、登出。

本文件职责：
    只做三件事：接收并校验入参、调用服务、声明响应模型。
    令牌怎么签、会话怎么落库、密码怎么校验，都在 app/services/auth_service.py。

数据流：
    请求：HTTP -> 本文件（LoginRequest 等校验）-> app/services/auth_service.py
          -> app/repositories/session_repo.py -> app/models/user_session.py
          -> sys_user_session 表
    响应：令牌字典/用户对象 -> app/schemas/auth.py 的 TokenOut 或 app/schemas/user.py 的 UserOut。
"""
from fastapi import APIRouter, status

from app.api.deps import DbSession
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshRequest, TokenOut
from app.schemas.common import Message
from app.schemas.user import UserCreate, UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: DbSession) -> UserOut:
    """注册新用户；重名由服务层抛 409。"""
    return AuthService(db).register(payload)


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, db: DbSession) -> TokenOut:
    """用户名密码登录，返回 access token 与 refresh token。"""
    return AuthService(db).login(payload.username, payload.password)


@router.post("/refresh", response_model=TokenOut)
def refresh(payload: RefreshRequest, db: DbSession) -> TokenOut:
    """用 refresh token 换一对新令牌；旧 refresh token 立即失效。"""
    return AuthService(db).refresh(payload.refresh_token)


@router.post("/logout", response_model=Message)
def logout(payload: LogoutRequest, db: DbSession) -> Message:
    """吊销 refresh token 对应的会话。"""
    return AuthService(db).logout(payload.refresh_token)
