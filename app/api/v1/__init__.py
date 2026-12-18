"""v1 版本路由汇总。

本文件职责：
    把各业务路由挂到同一个 APIRouter，由 app/main.py 统一加 /api/v1 前缀。

数据流：
    上游：app/api/v1/users.py、app/api/v1/auth.py、app/api/v1/admin.py 定义具体接口。
    下游：app/main.py 的 include_router。
"""
from fastapi import APIRouter

from app.api.v1 import admin, auth, rbac, users

api_router = APIRouter()
api_router.include_router(users.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
# RBAC 管理：角色/权限/授权关系（见 app/api/v1/rbac.py）
api_router.include_router(rbac.router)
