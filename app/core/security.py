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
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

# JWT 签名算法与密钥（密钥来自 app/core/config.py 的 SECRET_KEY）
ALGORITHM = "HS256"

# bcrypt 自带随机盐，同一密码每次哈希结果都不同
_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(raw: str) -> str:
    """明文密码 -> 哈希串。"""
    return _pwd.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    """校验明文与哈希是否匹配。"""
    return _pwd.verify(raw, hashed)


# ---- JWT 签发与解析（Phase 6 追加）----
# 数据流：app/services/auth_service.py 在登录/刷新时调用 create_access_token；
#         app/api/deps.py 的 get_current_user 调用 decode_token 校验请求头里的 token。
def create_access_token(subject: str) -> str:
    """签发短期 Access Token：subject 放用户主键，过期时间取配置。"""
    expire = datetime.now(UTC) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": subject, "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    """校验并解析 Access Token；无效或过期统一转成 401 业务异常。"""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise UnauthorizedError("token 无效或已过期") from exc
