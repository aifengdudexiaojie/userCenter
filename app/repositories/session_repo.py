"""会话仓储：针对 sys_user_session 的查询。

本文件职责：
    把"按 refresh token 哈希找会话"这类 SQL 细节收在这里，
    刷新令牌时支持加行锁，避免同一 token 并发刷新。

数据流：
    上游：app/models/user_session.py 的 SysUserSession 映射 sys_user_session 表；
          app/repositories/base.py 提供通用查询。
    下游：app/services/auth_service.py 在刷新/登出时调用。
"""
from sqlalchemy import select

from app.models import SysUserSession
from app.repositories.base import BaseRepository


class SessionRepository(BaseRepository[SysUserSession]):
    """sys_user_session 的查询集合。"""

    model = SysUserSession

    def get_by_refresh_hash(
        self, token_hash: str, *, for_update: bool = False
    ) -> SysUserSession | None:
        """按 refresh token 哈希取会话；for_update=True 时加行锁。"""
        stmt = select(SysUserSession).where(
            SysUserSession.refresh_token_hash == token_hash
        )
        if for_update:
            stmt = stmt.with_for_update()
        return self.db.execute(stmt).scalar_one_or_none()
