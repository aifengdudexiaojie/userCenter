"""通用响应结构。

本文件职责：
    放跨接口复用的简单响应体（目前只有统一错误信息）。
    与 ORM 无关，纯 Pydantic 模型，避免接口返回 ORM 对象本身。

数据流：
    上游：无。
    下游：app/main.py 的异常处理器返回 Message；
          app/api/v1/*.py 的 response_model 可按需引用。
"""
from pydantic import BaseModel


class Message(BaseModel):
    """统一的提示信息响应，如 {"detail": "用户名已存在"}。"""

    detail: str
