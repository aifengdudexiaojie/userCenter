"""业务异常定义。

本文件职责：
    给服务层一个"可以抛、且能指定 HTTP 状态码"的异常族，
    避免服务层直接依赖 fastapi.HTTPException（那样服务层就跑不出 Web 框架）。

数据流：
    上游：app/services/*.py 在业务规则不满足时 raise。
    下游：app/main.py 注册的异常处理器捕获后转成 {"detail": "..."} 响应。
"""


class AppError(Exception):
    """业务异常基类，status_code 由子类覆盖。"""

    status_code = 400

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ConflictError(AppError):
    """资源冲突，如用户名已被占用。"""

    status_code = 409


class NotFoundError(AppError):
    """资源不存在。"""

    status_code = 404


class UnauthorizedError(AppError):
    """未认证或凭证失效。"""

    status_code = 401


class ForbiddenError(AppError):
    """已认证但无权限，或账号被禁用。"""

    status_code = 403
