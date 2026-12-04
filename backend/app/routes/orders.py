from flask import Blueprint, g, jsonify, request

from ..auth import role_required
from ..constants import ROLE_CONSUMER
from ..errors import ApiError
from ..services import orders as svc

bp = Blueprint("orders", __name__)


@bp.post("/orders")
@role_required(ROLE_CONSUMER)
def create_order():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "validation_error", "請求內容必須是 JSON 物件")
    order = svc.create_order(g.current_user, data.get("listing_id"), data.get("quantity"))
    return jsonify(order.to_dict()), 201


@bp.get("/orders/mine")
@role_required(ROLE_CONSUMER)
def my_orders():
    orders = svc.list_my_orders(g.current_user, request.args.get("status") or None)
    return jsonify({"items": [o.to_dict() for o in orders]})


@bp.post("/orders/<int:order_id>/cancel")
@role_required(ROLE_CONSUMER)
def cancel_order(order_id):
    return jsonify(svc.cancel_order(g.current_user, order_id).to_dict())
