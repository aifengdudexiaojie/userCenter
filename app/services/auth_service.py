"""认证业务：注册、登录、刷新令牌轮换、登出。

本文件职责：
    1. 事务边界在这里（登录、刷新、登出各自 commit）；
    2. 令牌规则在这里（Access Token 用 JWT，Refresh Token 只存 SHA-256 哈希）；
    3. 查询交给 app/repositories/*.py，不直接写 select。

数据流：
    上游：app/api/v1/auth.py 传入 LoginRequest / RefreshRequest / LogoutRequest。
    下游：app/repositories/user_repo.py 查用户；
          app/repositories/session_repo.py 读写 sys_user_session；
          app/core/security.py 校验密码、签发/解析 JWT；
          app/models/user_session.py 的 SysUserSession 落库。
"""

# app/services/auth_service.py

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import create_access_token, verify_password
from app.models import SysUser, SysUserSession
from app.repositories.session_repo import SessionRepository
from app.repositories.user_repo import UserRepository
from app.services.user_service import UserService


class AuthService:
    """用户认证服务"""

    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.sessions = SessionRepository(db)

    # ---------------------------------------------------------
    # 基础工具
    # ---------------------------------------------------------

    @staticmethod
    def _hash_refresh_token(token: str) -> str:
        """计算 Refresh Token 的 SHA-256 哈希"""
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def _generate_refresh_token() -> str:
        """生成安全的随机 Refresh Token"""
        return secrets.token_urlsafe(48)

    @staticmethod
    def _get_now() -> datetime:
        return datetime.now(UTC)

    def _create_access_token(self, user: SysUser) -> str:
        """生成 JWT Access Token"""
        return create_access_token(subject=str(user.id))

    def _create_refresh_session(
        self,
        user_id,
        refresh_token: str,
    ) -> SysUserSession:
        """创建 Refresh Token 对应的数据库会话"""

        now = self._get_now()

        session = SysUserSession(
            user_id=user_id,
            refresh_token_hash=self._hash_refresh_token(refresh_token),
            status=1,
            expires_at=now + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            ),
            last_active_at=now,
            created_at=now,
        )

        self.db.add(session)

        return session

    # ---------------------------------------------------------
    # 注册
    # ---------------------------------------------------------

    def register(self, payload):
        """
        用户注册。

        复用 UserService.create，避免重复实现用户创建、
        密码哈希和用户字段校验逻辑。
        """
        user_service = UserService(self.db)

        return user_service.create(payload)

    # ---------------------------------------------------------
    # 登录
    # ---------------------------------------------------------

    def login(self, username: str, password: str) -> dict:
        """
        用户登录。

        1. 根据用户名查询用户
        2. 校验用户状态
        3. 验证密码
        4. 生成 Access Token
        5. 生成 Refresh Token
        6. 将 Refresh Token 的哈希写入数据库
        """

        user = self.users.get_by_username(username)

        # 用户不存在或密码错误，统一返回 401
        if user is None or not verify_password(
            password,
            user.password_hash,
        ):
            raise UnauthorizedError("用户名或密码错误")

        # 检查用户状态
        if user.status != 1:
            raise ForbiddenError("用户已被禁用")

        try:
            access_token = self._create_access_token(user)

            refresh_token = self._generate_refresh_token()

            # 保存 Refresh Token 哈希
            self._create_refresh_session(
                user_id=user.id,
                refresh_token=refresh_token,
            )

            user.last_login_at = self._get_now()

            self.db.commit()

            return {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer",
            }

        except Exception:
            self.db.rollback()
            raise

    # ---------------------------------------------------------
    # 刷新 Token
    # ---------------------------------------------------------

    def refresh(self, refresh_token: str) -> dict:
        """
        Refresh Token 轮换。

        1. 对传入 Token 计算 SHA-256
        2. 查询数据库中的对应会话
        3. 检查会话状态、吊销时间和过期时间
        4. 锁定并吊销旧会话
        5. 生成新的 Access Token 和 Refresh Token
        6. 保存新的 Refresh Token 哈希
        """

        token_hash = self._hash_refresh_token(refresh_token)
        now = self._get_now()

        try:
            # 使用行锁，防止同一个 Refresh Token 并发刷新
            old_session = self.sessions.get_by_refresh_hash(token_hash, for_update=True)

            # 会话不存在
            if old_session is None:
                raise UnauthorizedError("Refresh Token 无效")

            # 已吊销或已失效
            if (
                old_session.status != 1
                or old_session.revoked_at is not None
            ):
                raise UnauthorizedError("Refresh Token 已失效")

            # 检查过期时间
            if old_session.expires_at <= now:
                old_session.status = 0
                old_session.revoked_at = now

                self.db.commit()

                raise UnauthorizedError("Refresh Token 已过期")

            # 查询所属用户
            user = self.users.get(old_session.user_id)

            if user is None or user.status != 1:
                raise UnauthorizedError("用户不存在或已被禁用")

            # 生成新 Token
            new_access_token = self._create_access_token(user)

            new_refresh_token = self._generate_refresh_token()

            # 核心：吊销旧会话
            old_session.status = 0
            old_session.revoked_at = now

            # 创建新会话
            self._create_refresh_session(
                user_id=user.id,
                refresh_token=new_refresh_token,
            )

            # 一次性提交旧会话吊销和新会话创建
            self.db.commit()

            return {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer",
            }

        except Exception:
            self.db.rollback()
            raise

    # ---------------------------------------------------------
    # 退出登录
    # ---------------------------------------------------------

    def logout(self, refresh_token: str) -> dict:
        """
        退出登录。

        将对应 Refresh Token 会话设置为：
        status = 0
        revoked_at = 当前时间
        """

        token_hash = self._hash_refresh_token(refresh_token)

        try:
            session = self.sessions.get_by_refresh_hash(token_hash, for_update=True)

            if session is not None and session.status == 1:
                now = self._get_now()

                session.status = 0
                session.revoked_at = now

                self.db.commit()

            return {
                "detail": "退出登录成功"
            }

        except Exception:
            self.db.rollback()
            raise
