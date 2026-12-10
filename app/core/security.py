"""密码哈希与校验。

本文件职责：
    把明文密码变成不可逆哈希（bcrypt），并提供校验函数。
    这是目前唯一允许接触明文密码的地方：明文不写日志、不落库。

数据流：
    上游：app/schemas/user.py 的 UserCreate 携带明文密码。
    下游：app/services/user_service.py 调用 hash_password，把结果写入
          app/models/user.py 的 password_hash 字段。
          （JWT 签发与解析在 Phase 6 追加到本文件）
"""
from passlib.context import CryptContext

# bcrypt 自带随机盐，同一密码每次哈希结果都不同
_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(raw: str) -> str:
    """明文密码 -> 哈希串。"""
    return _pwd.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    """校验明文与哈希是否匹配。"""
    return _pwd.verify(raw, hashed)
