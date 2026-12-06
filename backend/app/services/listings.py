"""商品／店家的查詢與商家端 CRUD 邏輯（route 只負責解析參數）。"""

import math
from datetime import datetime, timezone

from sqlalchemy import func, select

from ..constants import CATEGORIES
from ..errors import ApiError
from ..extensions import db
from ..models import Listing, Store, utcnow

SORTS = ("distance", "price")
DEFAULT_LIMIT = 50
MAX_LIMIT = 100


def _invalid(message):
    return ApiError(400, "validation_error", message)


# ---------------------------------------------------------------- 距離


def haversine_km(lat1, lng1, lat2, lng2):
    """兩個 WGS84 座標的大圓距離（公里）。"""
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


# ---------------------------------------------------------------- 公開查詢


def available_clause(now):
    """「目前可預訂」條件：上架、有庫存、取餐時段未結束。"""
    return (Listing.is_active.is_(True), Listing.quantity > 0, Listing.pickup_end > now)


def search_listings(
    lat=None,
    lng=None,
    categories=None,
    min_price=None,
    max_price=None,
    only_available=True,
    radius_km=None,
    sort="distance",
    limit=DEFAULT_LIMIT,
):
    """GET /api/listings。回傳 (items: list[dict], total: int)。

    公開查詢一律不含已下架（is_active=false）商品；only_available=False 時仍會看到
    售完或已過取餐時段的商品。
    """
    if sort not in SORTS:
        raise _invalid("sort 必須是 distance 或 price")
    stmt = select(Listing).where(Listing.is_active.is_(True))
    if only_available:
        now = utcnow()
        stmt = stmt.where(Listing.quantity > 0, Listing.pickup_end > now)
    if categories:
        stmt = stmt.where(Listing.category.in_(categories))
    if min_price is not None:
        stmt = stmt.where(Listing.discount_price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Listing.discount_price <= max_price)
    rows = db.session.scalars(stmt).all()

    has_coords = lat is not None and lng is not None
    entries = []
    for row in rows:
        dist = haversine_km(lat, lng, row.store.lat, row.store.lng) if has_coords else None
        if has_coords and radius_km is not None and dist > radius_km:
            continue
        entries.append((row, dist))

    if sort == "price":
        entries.sort(key=lambda e: (e[0].discount_price, e[0].id))
    elif has_coords:
        entries.sort(key=lambda e: (e[1], e[0].id))
    else:  # 無座標：退回取餐結束時間升冪
        entries.sort(key=lambda e: (e[0].pickup_end, e[0].id))

    total = len(entries)
    items = [row.to_dict(distance_km=dist) for row, dist in entries[:limit]]
    return items, total


def get_listing_for_viewer(listing_id, viewer):
    """GET /api/listings/<id>：已下架商品只有該店店主看得到，其他人 404。"""
    listing = db.session.get(Listing, listing_id)
    if listing is None:
        raise ApiError(404, "not_found", "找不到此商品")
    if not listing.is_active:
        owns = (
            viewer is not None and viewer.store is not None and viewer.store.id == listing.store_id
        )
        if not owns:
            raise ApiError(404, "not_found", "找不到此商品")
    return listing


def list_stores():
    """GET /api/stores：每間店附 available_portions（目前可預訂總份數）與 listing_count
    （目前可預訂的商品數）。"""
    now = utcnow()
    agg = {
        store_id: (portions, count)
        for store_id, portions, count in db.session.execute(
            select(Listing.store_id, func.sum(Listing.quantity), func.count(Listing.id))
            .where(*available_clause(now))
            .group_by(Listing.store_id)
        )
    }
    items = []
    for store in db.session.scalars(select(Store).order_by(Store.id)):
        portions, count = agg.get(store.id, (0, 0))
        items.append(
            {**store.to_dict(), "available_portions": int(portions), "listing_count": count}
        )
    return items


def category_items():
    return [{"key": key, "label": label} for key, label in CATEGORIES.items()]


# ---------------------------------------------------------------- 商家端驗證

_LISTING_FIELDS = (
    "title",
    "description",
    "category",
    "original_price",
    "discount_price",
    "quantity",
    "weight_kg",
    "pickup_start",
    "pickup_end",
)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _parse_dt(value, label):
    if not isinstance(value, str) or not value.strip():
        raise _invalid(f"{label}必須是 ISO 8601 時間字串")
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        raise _invalid(f"{label}格式不正確，請使用 ISO 8601") from None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _validate_field(key, value):
    if key == "title":
        if not isinstance(value, str) or not value.strip():
            raise _invalid("請填寫商品名稱")
        if len(value.strip()) > 100:
            raise _invalid("商品名稱過長")
        return value.strip()
    if key == "description":
        if value is None:
            return ""
        if not isinstance(value, str):
            raise _invalid("商品說明格式不正確")
        return value.strip()
    if key == "category":
        if value not in CATEGORIES:
            raise _invalid("商品類別不正確")
        return value
    if key in ("original_price", "discount_price"):
        if not _is_int(value) or value <= 0:
            raise _invalid("價格必須是大於 0 的整數")
        return value
    if key == "quantity":
        if not _is_int(value) or value < 0:
            raise _invalid("數量必須是 0 以上的整數")
        return value
    if key == "weight_kg":
        if not _is_number(value) or not math.isfinite(value) or value <= 0:
            raise _invalid("每份重量必須大於 0")
        return float(value)
    if key in ("pickup_start", "pickup_end"):
        return _parse_dt(value, "取餐時間")
    raise AssertionError(key)  # pragma: no cover


def _check_cross_fields(values):
    if not 0 < values["discount_price"] < values["original_price"]:
        raise _invalid("折扣價必須大於 0 且小於原價")
    if values["pickup_end"] <= values["pickup_start"]:
        raise _invalid("取餐結束時間必須晚於開始時間")


def _require_body(data):
    if not isinstance(data, dict):
        raise _invalid("請求內容必須是 JSON 物件")


def create_listing(store, data):
    _require_body(data)
    values = {}
    for key in _LISTING_FIELDS:
        if key == "description" and data.get(key) is None:
            values[key] = ""
            continue
        if data.get(key) is None:
            raise _invalid(f"缺少必填欄位：{key}")
        values[key] = _validate_field(key, data[key])
    _check_cross_fields(values)
    listing = Listing(store_id=store.id, is_active=True, **values)
    db.session.add(listing)
    db.session.commit()
    return listing


def get_own_listing(store, listing_id):
    listing = db.session.get(Listing, listing_id)
    if listing is None or listing.store_id != store.id:
        raise ApiError(404, "not_found", "找不到此商品")
    return listing


def update_listing(store, listing_id, data):
    _require_body(data)
    listing = get_own_listing(store, listing_id)
    changes = {}
    for key in _LISTING_FIELDS:
        if key in data:
            if data[key] is None and key != "description":
                raise _invalid(f"{key} 不可為空")
            changes[key] = _validate_field(key, data[key])
    if "is_active" in data:
        if not isinstance(data["is_active"], bool):
            raise _invalid("is_active 必須是布林值")
        changes["is_active"] = data["is_active"]
    merged = {key: changes.get(key, getattr(listing, key)) for key in _LISTING_FIELDS}
    _check_cross_fields(merged)
    for key, value in changes.items():
        setattr(listing, key, value)
    db.session.commit()
    return listing


def soft_delete_listing(store, listing_id):
    """軟刪除：is_active=false，資料列保留（訂單仍參照它）。"""
    listing = get_own_listing(store, listing_id)
    listing.is_active = False
    db.session.commit()


def list_own_listings(store):
    return db.session.scalars(
        select(Listing).where(Listing.store_id == store.id).order_by(Listing.id.desc())
    ).all()


def update_store(store, data):
    _require_body(data)
    for key in ("name", "address"):
        if key in data:
            value = data[key]
            if not isinstance(value, str) or not value.strip():
                raise _invalid("店名與地址不可為空")
            if len(value.strip()) > (100 if key == "name" else 255):
                raise _invalid("店名或地址過長")
            setattr(store, key, value.strip())
    for key, label, low, high in (("lat", "緯度", -90, 90), ("lng", "經度", -180, 180)):
        if key in data:
            value = data[key]
            if not _is_number(value) or not low <= value <= high:
                raise _invalid(f"{label}必須是 {low} 到 {high} 之間的數字")
            setattr(store, key, float(value))
    if "phone" in data:
        value = data["phone"]
        if value is None:
            value = ""
        if not isinstance(value, str) or len(value.strip()) > 30:
            raise _invalid("電話格式不正確")
        store.phone = value.strip()
    db.session.commit()
    return store
