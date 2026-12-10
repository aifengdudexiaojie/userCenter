"""状态枚举：把数据库里的 0/1 小整数映射成语义化常量。

本文件职责：
    避免业务代码里出现裸数字 0/1，同时与表上的 CHECK (status IN (0,1)) 约束对应。

数据流：
    上游：无（纯 Python 枚举）。
    下游：app/models/__init__.py 统一导出；
          app/services/*.py、app/api/deps.py 用它判断启用/禁用、有效/已撤销。
"""
from enum import IntEnum


class UserStatus(IntEnum):
    DISABLED = 0
    ACTIVE = 1


class RoleStatus(IntEnum):
    DISABLED = 0
    ACTIVE = 1


class PermissionStatus(IntEnum):
    DISABLED = 0
    ACTIVE = 1


class SessionStatus(IntEnum):
    REVOKED = 0
    ACTIVE = 1