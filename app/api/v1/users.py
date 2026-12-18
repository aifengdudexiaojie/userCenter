"""用户接口：POST /api/v1/users、GET /api/v1/users。

本文件职责：
    只做三件事：接收并校验入参、调用服务、声明响应模型。
    不写 SQL、不判断业务规则、不提交事务。

数据流：
    请求：HTTP -> 本文件（UserCreate 校验）-> app/services/user_service.py
          -> app/repositories/user_repo.py -> app/models/user.py -> sys_user 表
    响应：SysUser -> app/schemas/user.py 的 UserOut -> JSON
"""
from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.user import UserCreate, UserOut
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["用户"])


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: DbSession) -> UserOut:
    """创建用户；重名时由服务层抛 409。"""
    return UserService(db).create(payload)


@router.get("", response_model=list[UserOut])
def list_users(db: DbSession, current_user: CurrentUser) -> list[UserOut]:
    """列出未删除用户；需要登录（CurrentUser 依赖会先校验 token 与账号状态）。"""
    return UserService(db).list_users()
