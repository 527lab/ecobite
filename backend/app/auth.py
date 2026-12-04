"""JWT 產生／驗證與 RBAC decorator。

後續 issue 直接使用：

    from app.auth import login_required, role_required

    @bp.get("/x")
    @role_required("merchant")
    def x():
        user = g.current_user
"""

from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request

from .errors import ApiError
from .extensions import db
from .models import User

ALGORITHM = "HS256"


def create_token(user, expires_in=None):
    """為使用者簽發 JWT（HS256，預設 JWT_EXPIRES_HOURS = 24 小時）。"""
    now = datetime.now(timezone.utc)
    if expires_in is None:
        expires_in = timedelta(hours=current_app.config["JWT_EXPIRES_HOURS"])
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "iat": now,
        "exp": now + expires_in,
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm=ALGORITHM)


def decode_token(token):
    """驗證並解碼 JWT；無效或過期丟 401 ApiError。"""
    try:
        return jwt.decode(
            token,
            current_app.config["JWT_SECRET"],
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "unauthorized", "登入已過期，請重新登入") from None
    except jwt.InvalidTokenError:
        raise ApiError(401, "unauthorized", "登入憑證無效，請重新登入") from None


def _load_current_user():
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise ApiError(401, "unauthorized", "請先登入")
    payload = decode_token(token.strip())
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        raise ApiError(401, "unauthorized", "登入憑證無效，請重新登入") from None
    user = db.session.get(User, user_id)
    if user is None:
        raise ApiError(401, "unauthorized", "帳號不存在，請重新登入")
    return user


def login_required(fn):
    """需登入；目前使用者放在 g.current_user。未登入 401 unauthorized。"""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.current_user = _load_current_user()
        return fn(*args, **kwargs)

    return wrapper


def role_required(*roles):
    """需登入且角色在 roles 內，否則 403 forbidden。可傳多個角色。"""
    if not roles:
        raise ValueError("role_required 至少需要一個角色")

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _load_current_user()
            if user.role not in roles:
                raise ApiError(403, "forbidden", "沒有權限執行此操作")
            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator
