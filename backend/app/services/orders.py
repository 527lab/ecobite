"""訂單邏輯：原子扣庫存、取消、核銷。

防超賣的關鍵：庫存只透過「單一條件式 UPDATE」增減，不做「先查再改」。
- 下單：UPDATE listings SET quantity = quantity - :n WHERE id AND is_active AND quantity >= :n
  AND pickup_end > now；rowcount == 0 → 409 sold_out，且不建立訂單。
- 取消／完成：UPDATE orders SET status = ... WHERE id AND status = 'reserved'；
  rowcount == 1 才做後續（加回庫存／累加減碳），所以只會發生一次。
"""

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from ..constants import (
    CO2E_PER_KG,
    MAX_ORDER_QUANTITY,
    ORDER_CANCELLED,
    ORDER_COMPLETED,
    ORDER_RESERVED,
    ORDER_STATUSES,
)
from ..errors import ApiError
from ..extensions import db
from ..models import Listing, Order, User, generate_verify_code, utcnow

# 核銷碼撞碼時整筆交易重試的次數（碼空間 32^8，實際幾乎不會撞）
VERIFY_CODE_ATTEMPTS = 5


def _sold_out():
    return ApiError(409, "sold_out", "此商品已售完、已下架或已過取餐時段")


def create_order(user, listing_id, quantity):
    """原子扣庫存並建立 reserved 訂單。回傳 Order。"""
    if isinstance(listing_id, bool) or not isinstance(listing_id, int):
        raise ApiError(400, "validation_error", "listing_id 必須是整數")
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise ApiError(400, "validation_error", "quantity 必須是整數")
    if not 1 <= quantity <= MAX_ORDER_QUANTITY:
        raise ApiError(400, "validation_error", f"預訂份數必須介於 1 到 {MAX_ORDER_QUANTITY}")
    if db.session.get(Listing, listing_id) is None:
        raise ApiError(404, "not_found", "找不到此商品")

    for _ in range(VERIFY_CODE_ATTEMPTS):
        # 這是唯一扣庫存的地方：單一條件式 UPDATE，rowcount 判斷成敗
        result = db.session.execute(
            update(Listing)
            .where(
                Listing.id == listing_id,
                Listing.is_active.is_(True),
                Listing.quantity >= quantity,
                Listing.pickup_end > utcnow(),
            )
            .values(quantity=Listing.quantity - quantity)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount == 0:
            db.session.rollback()
            raise _sold_out()
        # 同一交易內讀回（已持有該列寫鎖）取得當下單價快照
        listing = db.session.get(Listing, listing_id, populate_existing=True)
        order = Order(
            user_id=user.id,
            listing_id=listing.id,
            quantity=quantity,
            status=ORDER_RESERVED,
            verify_code=generate_verify_code(),
            unit_price=listing.discount_price,
            unit_original_price=listing.original_price,
            unit_weight_kg=listing.weight_kg,
        )
        db.session.add(order)
        try:
            db.session.commit()
        except IntegrityError:
            # 核銷碼撞碼：整筆交易（含扣庫存）回滾後重來
            db.session.rollback()
            continue
        return order
    raise ApiError(500, "internal_error", "無法產生核銷碼，請稍後再試")


def _check_status(status):
    if status is not None and status not in ORDER_STATUSES:
        raise ApiError(400, "validation_error", "status 必須是 reserved、completed 或 cancelled")


def list_my_orders(user, status=None):
    _check_status(status)
    stmt = (
        select(Order)
        .where(Order.user_id == user.id)
        .options(selectinload(Order.listing).selectinload(Listing.store))
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    if status:
        stmt = stmt.where(Order.status == status)
    return db.session.scalars(stmt).all()


def cancel_order(user, order_id):
    """取消自己的 reserved 訂單並原子加回庫存（只會加一次）。"""
    order = db.session.scalars(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    ).first()
    if order is None:
        raise ApiError(404, "not_found", "找不到此訂單")
    result = db.session.execute(
        update(Order)
        .where(Order.id == order.id, Order.status == ORDER_RESERVED)
        .values(status=ORDER_CANCELLED)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        db.session.rollback()
        raise ApiError(409, "conflict", "只有待取餐的訂單可以取消")
    db.session.execute(
        update(Listing)
        .where(Listing.id == order.listing_id)
        .values(quantity=Listing.quantity + order.quantity)
        .execution_options(synchronize_session=False)
    )
    db.session.commit()
    db.session.refresh(order)
    return order


# ---------------------------------------------------------------- 商家端


def list_store_orders(store, status=ORDER_RESERVED):
    _check_status(status)
    stmt = (
        select(Order)
        .join(Listing, Order.listing_id == Listing.id)
        .where(Listing.store_id == store.id)
        .options(
            selectinload(Order.listing).selectinload(Listing.store),
            selectinload(Order.user),
        )
        .order_by(Order.created_at.asc(), Order.id.asc())
    )
    if status:
        stmt = stmt.where(Order.status == status)
    return db.session.scalars(stmt).all()


def _find_store_order(store, *conditions):
    return db.session.scalars(
        select(Order)
        .join(Listing, Order.listing_id == Listing.id)
        .where(Listing.store_id == store.id, *conditions)
    ).first()


def _complete(order):
    """reserved → completed，並原子累加消費者 total_co2_saved。"""
    now = utcnow()
    result = db.session.execute(
        update(Order)
        .where(Order.id == order.id, Order.status == ORDER_RESERVED)
        .values(status=ORDER_COMPLETED, completed_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        db.session.rollback()
        raise ApiError(409, "conflict", "此訂單已完成或已取消")
    co2 = order.quantity * order.unit_weight_kg * CO2E_PER_KG
    db.session.execute(
        update(User)
        .where(User.id == order.user_id)
        .values(total_co2_saved=User.total_co2_saved + co2)
        .execution_options(synchronize_session=False)
    )
    db.session.commit()
    db.session.refresh(order)
    return order


def complete_order(store, order_id):
    order = _find_store_order(store, Order.id == order_id)
    if order is None:
        raise ApiError(404, "not_found", "找不到此訂單")
    return _complete(order)


def verify_order(store, verify_code):
    if not isinstance(verify_code, str) or not verify_code.strip():
        raise ApiError(400, "validation_error", "請輸入核銷碼")
    order = _find_store_order(store, Order.verify_code == verify_code.strip().upper())
    if order is None:
        raise ApiError(404, "not_found", "找不到此核銷碼")
    return _complete(order)
