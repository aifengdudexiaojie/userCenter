"""用户业务：注册与查询。

本文件职责：
    1. 事务边界在这里 —— 只有本层调用 commit()；
    2. 业务规则在这里 —— 重名判断、密码转哈希；
    3. 不直接写 SQL，查询一律委托 app/repositories/user_repo.py。

数据流：
    上游：app/api/v1/users.py 传入 UserCreate、app/api/deps.py 注入 Session。
    下游：app/repositories/user_repo.py 查重；
          app/core/security.py 哈希密码；
          app/models/user.py 的 SysUser 落库；
          返回值交给 app/schemas/user.py 的 UserOut 序列化。
"""
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.security import hash_password
from app.models import SysUser
from app.repositories.user_repo import UserRepository
from app.schemas.user import UserCreate


class UserService:
    """用户相关用例。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def create(self, payload: UserCreate) -> SysUser:
        """创建用户：查重 -> 哈希密码 -> 落库 -> 返回持久化对象。"""
        if self.users.get_by_username(payload.username) is not None:
            raise ConflictError("用户名已存在")

        user = SysUser(
            username=payload.username,
            email=payload.email,
            phone=payload.phone,
            nickname=payload.nickname,
            # 明文密码到此为止，库里只留哈希
            password_hash=hash_password(payload.password),
        )
        self.db.add(user)
        # 事务边界在服务层：提交后数据对其他请求可见
        self.db.commit()
        # commit 后刷新，拿到数据库生成的主键与默认时间
        self.db.refresh(user)
        return user

    def list_users(self) -> list[SysUser]:
        """列出所有未删除用户。"""
        return self.users.list_all()
