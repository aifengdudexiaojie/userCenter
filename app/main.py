"""应用入口：装配路由、异常处理与健康检查。

本文件职责：
    只做"装配"，不写业务：
      1. 创建 FastAPI 实例；
      2. 挂载 app/api/v1 的全部路由（统一前缀 /api/v1）；
      3. 把服务层抛出的 AppError 转成统一 JSON 错误响应；
      4. 保留 /health 供探活。

数据流：
    请求：HTTP -> app/api/v1/*.py -> app/services/*.py -> app/repositories/*.py
          -> app/models/*.py -> 数据库（app/db/session.py 提供连接）。
    错误：app/services/*.py 抛 AppError -> 本文件处理器 -> {"detail": "..."}。
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.exceptions import AppError

app = FastAPI(
    title="userCenter",
    description="用户管理中心",
    version="1.0.0"
)

# 所有业务接口统一挂在 /api/v1 下
app.include_router(api_router, prefix="/api/v1")


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """把业务异常翻译成 HTTP 响应，避免服务层依赖 Web 框架。"""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/health")
def health():
    return {"status": "ok"}
