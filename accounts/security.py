import time
from typing import Optional, Dict, Any
import uuid
import bcrypt
import jwt
from django.conf import settings



# JWT: access / refresh


def make_access_jwt(user_id: int) -> str:
    """
    Создает access JWT для пользователя.

    Access-токен:
    - короткоживущий
    - используется для аутентификации запросов к API
    - хранится на клиенте и передается в заголовке:
        Authorization: Bearer <access>

    Поля payload:
    - sub: subject (идентификатор пользователя) в виде строки
    - type: "access" чтобы отличать от refresh
    - iat: issued at (время выпуска)
    - exp: expiration time (время истечения)
    """
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + int(settings.JWT_ACCESS_EXPIRE_SECONDS),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def make_refresh_jwt(user_id: int, jti: str) -> str:
    """
    Создает refresh JWT для пользователя.

    Refresh-токен:
    - живет дольше
    - используется ТОЛЬКО для получения нового access-токена
    - обычно хранится более осторожно (httpOnly cookie или secure storage)
    - должен быть "отзываемым" → поэтому добавляем jti и храним его в БД

    Поля payload:
    - sub: id пользователя (строка)
    - type: "refresh"
    - jti: уникальный идентификатор токена (для хранения/ревокации/rotation)
    - iat/exp: как обычно
    """
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": jti,
        "iat": now,
        "exp": now + int(settings.JWT_REFRESH_EXPIRE_SECONDS),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_jwt(token: str) -> Optional[Dict[str, Any]]:
    """
    Декодирует JWT и проверяет подпись + exp автоматически (PyJWT делает это сам).

    Возвращает payload (dict), если токен валиден.
    Возвращает None, если токен битый/просрочен/подпись неверна.

    Важно:
    - если позже появятся iss/aud, их тоже стоит проверять тут.
    """
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None



# Пароли: hash / verify


def hash_password(password: str) -> str:
    """
    Хеширует пароль с помощью bcrypt.

    Почему bcrypt:
    - медленный (это хорошо для защиты от перебора)
    - включает соль внутри результата (salt "вшит" в хеш)
    - проверка делается через bcrypt.checkpw

    Возвращаем строку, которую можно хранить в БД (password_hash).
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """
    Проверяет пароль против bcrypt-хеша из базы.

    Возвращает True/False.
    Exception перехватываем на всякий случай, чтобы не ронять auth поток
    при неожиданном формате хеша.
    """
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False



# Legacy / старый JWT


def make_jwt(user_id: int) -> str:
    """
    Впоследствии можно использовать make_access_jwt/make_refresh_jwt.
    """
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + int(settings.JWT_EXPIRE_SECONDS),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
