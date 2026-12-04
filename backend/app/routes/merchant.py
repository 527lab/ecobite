from flask import Blueprint, g, jsonify, request

from ..auth import role_required
from ..constants import ORDER_RESERVED, ROLE_MERCHANT
from ..errors import ApiError
from ..services import listings as listing_svc
from ..services import orders as order_svc

bp = Blueprint("merchant", __name__)


def _store():
    store = g.current_user.store
    if store is None:
        raise ApiError(404, "not_found", "此帳號沒有店家")
    return store


def _json():
    return request.get_json(silent=True)


@bp.get("/merchant/store")
@role_required(ROLE_MERCHANT)
def get_store():
    return jsonify(_store().to_dict())


@bp.put("/merchant/store")
@role_required(ROLE_MERCHANT)
def put_store():
    return jsonify(listing_svc.update_store(_store(), _json()).to_dict())


@bp.get("/merchant/listings")
@role_required(ROLE_MERCHANT)
def list_listings():
    items = listing_svc.list_own_listings(_store())
    return jsonify({"items": [x.to_dict() for x in items]})


@bp.post("/merchant/listings")
@role_required(ROLE_MERCHANT)
def create_listing():
    return jsonify(listing_svc.create_listing(_store(), _json()).to_dict()), 201


@bp.patch("/merchant/listings/<int:listing_id>")
@role_required(ROLE_MERCHANT)
def patch_listing(listing_id):
    return jsonify(listing_svc.update_listing(_store(), listing_id, _json()).to_dict())


@bp.delete("/merchant/listings/<int:listing_id>")
@role_required(ROLE_MERCHANT)
def delete_listing(listing_id):
    listing_svc.soft_delete_listing(_store(), listing_id)
    return "", 204


@bp.get("/merchant/orders")
@role_required(ROLE_MERCHANT)
def list_orders():
    status = request.args.get("status") or ORDER_RESERVED
    orders = order_svc.list_store_orders(_store(), status)
    return jsonify({"items": [o.to_dict(include_user=True) for o in orders]})


@bp.post("/merchant/orders/verify")
@role_required(ROLE_MERCHANT)
def verify_order():
    data = _json()
    if not isinstance(data, dict):
        raise ApiError(400, "validation_error", "請求內容必須是 JSON 物件")
    order = order_svc.verify_order(_store(), data.get("verify_code"))
    return jsonify(order.to_dict(include_user=True))


@bp.post("/merchant/orders/<int:order_id>/complete")
@role_required(ROLE_MERCHANT)
def complete_order(order_id):
    return jsonify(order_svc.complete_order(_store(), order_id).to_dict(include_user=True))
