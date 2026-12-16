from flask import Blueprint, g, jsonify, request

from ..auth import _load_current_user
from ..constants import CATEGORIES
from ..errors import ApiError
from ..services import listings as svc

bp = Blueprint("listings", __name__)


def _invalid(message):
    return ApiError(400, "validation_error", message)


def _float_arg(name):
    raw = request.args.get(name)
    if raw is None or raw.strip() == "":
        return None
    try:
        value = float(raw)
    except ValueError:
        raise _invalid(f"{name} 必須是數字") from None
    if value != value or value in (float("inf"), float("-inf")):
        raise _invalid(f"{name} 必須是數字")
    return value


def _int_arg(name):
    raw = request.args.get(name)
    if raw is None or raw.strip() == "":
        return None
    try:
        return int(raw)
    except ValueError:
        raise _invalid(f"{name} 必須是整數") from None


def _categories():
    result = []
    for raw in request.args.getlist("category"):
        result.extend(part.strip() for part in raw.split(",") if part.strip())
    unknown = [c for c in result if c not in CATEGORIES]
    if unknown:
        raise _invalid(f"未知的商品類別：{', '.join(unknown)}")
    return result


@bp.get("/listings")
def list_listings():
    lat, lng = _float_arg("lat"), _float_arg("lng")
    if (lat is None) != (lng is None):
        raise _invalid("lat 與 lng 必須同時提供")
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise _invalid("座標超出範圍")
    limit = _int_arg("limit")
    if limit is None:
        limit = svc.DEFAULT_LIMIT
    elif limit < 1:
        raise _invalid("limit 必須大於 0")
    limit = min(limit, svc.MAX_LIMIT)
    radius_km = _float_arg("radius_km")
    if radius_km is not None and radius_km < 0:
        raise _invalid("radius_km 不可為負數")
    only_available = request.args.get("only_available", "1").strip().lower() not in (
        "0",
        "false",
        "no",
    )
    items, total = svc.search_listings(
        lat=lat,
        lng=lng,
        categories=_categories(),
        min_price=_int_arg("min_price"),
        max_price=_int_arg("max_price"),
        only_available=only_available,
        radius_km=radius_km,
        sort=request.args.get("sort", "distance"),
        limit=limit,
    )
    return jsonify({"items": items, "total": total})


@bp.get("/listings/<int:listing_id>")
def get_listing(listing_id):
    try:  # 公開端點：帶了有效 token 才辨識店主，無效或沒帶一律當訪客
        viewer = _load_current_user()
    except ApiError:
        viewer = None
    g.current_user = viewer
    return jsonify(svc.get_listing_for_viewer(listing_id, viewer).to_dict())


@bp.get("/stores")
def list_stores():
    return jsonify({"items": svc.list_stores()})


@bp.get("/categories")
def list_categories():
    return jsonify({"items": svc.category_items()})


@bp.get("/chain-stores")
def list_chain_stores():
    """附近 7-ELEVEN／全家門市與目前的即期折扣狀態（公開；資料見 services/chain_stores.py）。"""
    from ..services import chain_stores

    lat, lng = _float_arg("lat"), _float_arg("lng")
    if (lat is None) != (lng is None):
        raise _invalid("lat 與 lng 必須同時提供")
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise _invalid("座標超出範圍")
    radius_km = _float_arg("radius_km")
    if radius_km is not None and radius_km <= 0:
        raise _invalid("radius_km 必須大於 0")
    chain = request.args.get("chain") or None
    if chain is not None and chain not in chain_stores.load_data()["chains"]:
        raise _invalid("chain 只能是 seven 或 family")
    limit = _int_arg("limit")
    if limit is not None and limit < 1:
        raise _invalid("limit 必須大於 0")
    return jsonify(chain_stores.list_chain_stores(lat, lng, radius_km, chain, limit=limit))
