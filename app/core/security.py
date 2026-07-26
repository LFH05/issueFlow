from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.core.config import settings

# 在模块加载时创建一次密码工具，避免每次调用函数都重复构造。
# recommended 当前使用 Argon2，并由 pwdlib 维护推荐的安全参数。
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """将明文密码转换为带随机盐的安全哈希。"""
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """校验明文密码是否与已保存的哈希匹配。"""
    try:
        return password_hash.verify(password, hashed_password)
    except UnknownHashError:
        # 数据库中的哈希格式异常时按验证失败处理，避免认证接口返回 500。
        return False


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    now = datetime.now(UTC)
    expires_at = now + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {
        "sub": subject,
        "iat": now,
        "exp": expires_at,
    }

    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
