"""管理探针接口：用于验证"认证 + 权限"依赖是否生效。

本文件职责：
    提供一个受权限保护的示例接口，不承载业务。
    真正接入业务时，把 require_permission("admin:ping") 换成对应权限码即可。

数据流：
    请求：HTTP -> app/api/deps.py 的 CurrentUser（解析 token、查用户）
          -> require_permission("admin:ping")（沿 用户->角色->权限 校验）
          -> 本文件返回结果。
    失败：无 token 401，缺权限 403，由 app/core/exceptions.py 的统一处理器转 JSON。
"""
from typing import Annotated

from fastapi import APIRouter

from app.api.deps import require_permission
from app.models import SysUser

router = APIRouter(prefix="/admin", tags=["管理"])


@router.get("/ping")
def ping(
    user: Annotated[SysUser, require_permission("admin:ping")],
) -> dict[str, str]:
    """需要 admin:ping 权限才能访问。"""
    return {"pong": user.username}
