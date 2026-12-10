"""FastAPI 依赖：把"会话"和（后续的）"当前用户"注入路由。

本文件职责：
    统一声明接口层可复用的依赖类型，路由函数只写 DbSession，不关心会话怎么建、怎么关。

数据流：
    上游：app/db/session.py 的 get_db（会话生命周期：借用 -> 异常回滚 -> 关闭）。
    下游：app/api/v1/users.py 等路由通过参数注解 DbSession 拿到 Session，
          再交给 app/services/*.py。
"""
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db

# 路由里写 db: DbSession 即可获得一个请求级 Session
DbSession = Annotated[Session, Depends(get_db)]
