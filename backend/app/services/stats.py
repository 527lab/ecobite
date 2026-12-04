"""永續統計：份數、重量、節省金額、減碳量（docs/SPEC.md「永續量化」）。

- 只計 `completed` 訂單，且一律使用訂單上的快照欄位（unit_*），商品之後改價不影響統計。
- 全部以 SQL 聚合（func.sum / group by）完成，不把訂單載進記憶體。
- 減碳量 = 重量 × CO2E_PER_KG（常數在 app/constants.py）；重量與減碳量輸出時四捨五入到小數 2 位。
- 趨勢的「日」以 Asia/Taipei（UTC+8，無日光節約）為界；資料庫時間一律是 naive UTC。
"""

from datetime import datetime, timedelta

from sqlalchemy import func, text

from ..constants import CO2E_PER_KG, ORDER_COMPLETED, ORDER_RESERVED
from ..extensions import db
from ..models import Listing, Order, Store, utcnow

TAIPEI_OFFSET = timedelta(hours=8)

FACTOR = {
    "co2e_per_kg": CO2E_PER_KG,
    "source": "Too Good To Go 官方影響力計算（每拯救一餐約減少 2.7 kg CO₂e）",
    "source_url": "https://www.toogoodtogo.com/en-us/about-us/our-impact-calculation",
    "assumption": "1 餐約 1 kg 食物；採國外 2024 年生命週期評估，假設台灣情境相近",
}

# 聚合欄位（只在 completed 的訂單上使用）
_MEALS = func.coalesce(func.sum(Order.quantity), 0)
_WEIGHT = func.coalesce(func.sum(Order.quantity * Order.unit_weight_kg), 0.0)
_SAVED = func.coalesce(func.sum(Order.quantity * (Order.unit_original_price - Order.unit_price)), 0)


def _co2e(weight_kg):
    return round(float(weight_kg) * CO2E_PER_KG, 2)


def _figures(meals, weight_kg):
    """份數＋重量 → API 輸出的 meals / weight_kg / co2e_kg（co2e 以未四捨五入的重量計算）。"""
    return {
        "meals": int(meals),
        "weight_kg": round(float(weight_kg), 2),
        "co2e_kg": _co2e(weight_kg),
    }


def taipei_today():
    """Asia/Taipei 的今天日期。"""
    return (utcnow() + TAIPEI_OFFSET).date()


def _taipei_date_expr(column):
    """把 naive UTC 欄位換成 Asia/Taipei 日期的 SQL 運算式（依資料庫方言）。"""
    dialect = db.session.get_bind().dialect.name
    if dialect == "postgresql":
        return func.date(func.timezone("Asia/Taipei", func.timezone("UTC", column)))
    # SQLite（開發／測試）：date(ts, '+8 hours')
    return func.date(column, text("'+8 hours'"))


def overview():
    meals, weight, saved = db.session.query(_MEALS, _WEIGHT, _SAVED).filter(
        Order.status == ORDER_COMPLETED
    ).one()
    stores = db.session.query(func.count(Store.id)).scalar() or 0
    return {
        **_figures(meals, weight),
        "saved_ntd": int(saved),
        "stores": int(stores),
        "factor": dict(FACTOR),
    }


def trend(days):
    """近 days 日（含今天）每日統計；沒有訂單的日子補 0。以 completed_at 的 Taipei 日期歸日。"""
    today = taipei_today()
    first = today - timedelta(days=days - 1)
    # 視窗的 UTC 邊界：Taipei first 00:00 ≤ completed_at < Taipei (today+1) 00:00
    start_utc = _taipei_midnight_utc(first)
    end_utc = _taipei_midnight_utc(today + timedelta(days=1))

    day = _taipei_date_expr(Order.completed_at)
    rows = (
        db.session.query(day, _MEALS, _WEIGHT)
        .filter(
            Order.status == ORDER_COMPLETED,
            Order.completed_at >= start_utc,
            Order.completed_at < end_utc,
        )
        .group_by(day)
        .all()
    )
    by_date = {str(d): (m, w) for d, m, w in rows}

    items = []
    for i in range(days):
        d = (first + timedelta(days=i)).isoformat()
        meals, weight = by_date.get(d, (0, 0.0))
        items.append({"date": d, **_figures(meals, weight)})
    return {"items": items}


def _taipei_midnight_utc(date):
    """Taipei 某日 00:00 對應的 naive UTC 時間。"""
    return datetime(date.year, date.month, date.day) - TAIPEI_OFFSET


def stores_ranking(limit):
    """店家惜食排行：依 completed 份數降冪（同分依店家 id 升冪，結果穩定）。"""
    meals = func.sum(Order.quantity)
    rows = (
        db.session.query(Store.id, Store.name, meals, _WEIGHT)
        .select_from(Order)
        .join(Listing, Order.listing_id == Listing.id)
        .join(Store, Listing.store_id == Store.id)
        .filter(Order.status == ORDER_COMPLETED)
        .group_by(Store.id, Store.name)
        .order_by(meals.desc(), Store.id.asc())
        .limit(limit)
        .all()
    )
    return {
        "items": [
            {"store": {"id": sid, "name": name}, **_figures(m, w)} for sid, name, m, w in rows
        ]
    }


def user_stats(user_id):
    """個人成就：只算 completed 的份數／重量／金額；另附 completed 與 reserved 的訂單數。"""
    meals, weight, saved = (
        db.session.query(_MEALS, _WEIGHT, _SAVED)
        .filter(Order.user_id == user_id, Order.status == ORDER_COMPLETED)
        .one()
    )
    counts = dict(
        db.session.query(Order.status, func.count(Order.id))
        .filter(Order.user_id == user_id, Order.status.in_([ORDER_COMPLETED, ORDER_RESERVED]))
        .group_by(Order.status)
        .all()
    )
    return {
        **_figures(meals, weight),
        "saved_ntd": int(saved),
        "orders_completed": int(counts.get(ORDER_COMPLETED, 0)),
        "orders_reserved": int(counts.get(ORDER_RESERVED, 0)),
    }
