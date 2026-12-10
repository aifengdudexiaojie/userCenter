"""用户仓储：只负责针对 sys_user 的查询。

本文件职责：
    把"按用户名找用户"这类 SQL 细节关在这里，服务层不关心表结构。
    不提交事务，事务边界在 app/services/user_service.py。

数据流：
    上游：app/models/user.py 的 SysUser 映射 sys_user 表；
          app/repositories/base.py 提供通用查询。
    下游：app/services/user_service.py 调用 get_by_username 做重名判断。
"""
from sqlalchemy import select

from app.models import SysUser
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[SysUser]):
    """sys_user 的查询集合。"""

    model = SysUser

    def get_by_username(self, username: str) -> SysUser | None:
        """按用户名取未删除的用户；不存在返回 None。"""
        stmt = select(SysUser).where(
            SysUser.username == username,
            SysUser.deleted_at.is_(None),
        )
        return self.db.execute(stmt).scalar_one_or_none()
