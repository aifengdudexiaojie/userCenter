"""仓储基类：把"查表"收敛到一处。

本文件职责：
    提供按主键取单条、取列表两个通用操作，并统一过滤软删除记录。
    业务层不直接写 select()，以后换查询方式（分页、权限过滤）只改这里。

数据流：
    上游：app/db/session.py 借出 Session（由 api 层注入）。
    下游：app/repositories/user_repo.py 等子类继承并补充专属查询；
          查询结果交给 app/services/*.py 做业务判断。

：统一处理一些类似 软删除中的 deleted_at is null的过滤 还包括分页 排序等操作
完成sql的拼写 并把结果以ORM对象的形式返回
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import Base


class BaseRepository[ModelT: Base]:
    """通用查询：子类只需声明 model。

    使用 Python 3.12 的类型参数语法，ModelT 被约束为 ORM 模型。
    """

    model: type[ModelT]

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, pk: object) -> ModelT | None:
        """按主键取一条（未删除的记录）。"""
        obj = self.db.get(self.model, pk)
        if obj is None:
            return None
        # 有软删除字段的模型要求 deleted_at 为空才算有效
        if getattr(obj, "deleted_at", None) is not None:
            return None
        return obj

    def list_all(self) -> list[ModelT]:
        """取全部未删除记录。

        软删除过滤放在仓储层，避免每个调用方各写一遍、漏写就查出已删除数据。
        """
        stmt = select(self.model)
        deleted_at = getattr(self.model, "deleted_at", None)
        if deleted_at is not None:
            stmt = stmt.where(deleted_at.is_(None))
        return list(self.db.execute(stmt).scalars())
