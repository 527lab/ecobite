import re

from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth import create_token, login_required
from ..constants import PASSWORD_MIN_LENGTH, ROLE_MERCHANT, ROLES
from ..errors import ApiError
from ..extensions import db
from ..models import Store, User

bp = Blueprint("auth", __name__)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "validation_error", "請求內容必須是 JSON 物件")
    return data


def _text(data, key, label, required=True, max_len=255):
    value = data.get(key)
    if value is None or value == "":
        if required:
            raise ApiError(400, "validation_error", f"請填寫{label}")
        return ""
    if not isinstance(value, str):
        raise ApiError(400, "validation_error", f"{label}格式不正確")
    value = value.strip()
    if required and not value:
        raise ApiError(400, "validation_error", f"請填寫{label}")
    if len(value) > max_len:
        raise ApiError(400, "validation_error", f"{label}過長")
    return value


def _coord(data, key, label, low, high):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ApiError(400, "validation_error", f"{label}必須是數字")
    if not low <= value <= high:
        raise ApiError(400, "validation_error", f"{label}超出範圍")
    return float(value)


def _parse_store(data):
    store = data.get("store")
    if not isinstance(store, dict):
        raise ApiError(400, "validation_error", "商家註冊必須提供店家資料")
    return {
        "name": _text(store, "name", "店名", max_len=100),
        "address": _text(store, "address", "店家地址"),
        "lat": _coord(store, "lat", "緯度", -90, 90),
        "lng": _coord(store, "lng", "經度", -180, 180),
        "phone": _text(store, "phone", "電話", required=False, max_len=30),
    }


def _auth_response(user, status):
    return jsonify({"token": create_token(user), "user": user.to_dict()}), status


@bp.post("/auth/register")
def register():
    data = _body()
    email = _text(data, "email", "Email").lower()
    if not _EMAIL_RE.match(email):
        raise ApiError(400, "validation_error", "Email 格式不正確")
    password = data.get("password")
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise ApiError(400, "validation_error", f"密碼至少需要 {PASSWORD_MIN_LENGTH} 個字元")
    role = data.get("role")
    if role not in ROLES:
        raise ApiError(400, "validation_error", "角色必須是 consumer 或 merchant")
    display_name = _text(data, "display_name", "顯示名稱", required=False, max_len=100)
    store_data = _parse_store(data) if role == ROLE_MERCHANT else None

    if User.query.filter_by(email=email).first():
        raise ApiError(409, "conflict", "此 Email 已被註冊")

    user = User(email=email, role=role, display_name=display_name or email.split("@")[0])
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.flush()
        if store_data:
            db.session.add(Store(owner_id=user.id, **store_data))
        db.session.commit()
    except IntegrityError:
        # 併發註冊同一 email：unique 約束擋下
        db.session.rollback()
        raise ApiError(409, "conflict", "此 Email 已被註冊") from None
    return _auth_response(user, 201)


@bp.post("/auth/login")
def login():
    data = _body()
    email = data.get("email")
    password = data.get("password")
    user = None
    if isinstance(email, str) and isinstance(password, str):
        user = User.query.filter_by(email=email.strip().lower()).first()
    if user is None or not user.check_password(password):
        raise ApiError(401, "unauthorized", "Email 或密碼錯誤")
    return _auth_response(user, 200)


@bp.get("/auth/me")
@login_required
def me():
    user = g.current_user
    body = {"user": user.to_dict()}
    if user.role == ROLE_MERCHANT and user.store is not None:
        body["store"] = user.store.to_dict()
    return jsonify(body)
