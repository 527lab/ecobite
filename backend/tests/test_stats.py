"""統計 API 測試：用 factory 直接建立訂單，不依賴訂單 API。"""

from datetime import datetime, timedelta
from itertools import count

import pytest

from app.constants import CO2E_PER_KG
from app.extensions import db
from app.models import Listing, Order, Store, User
from app.seed import seed_database

# 固定「現在」：Asia/Taipei 2026-12-04 12:00（= UTC 04:00）
NOW_UTC = datetime(2026, 12, 4, 4, 0)

_seq = count(1)


@pytest.fixture(autouse=True)
def frozen_now(monkeypatch):
    monkeypatch.setattr("app.services.stats.utcnow", lambda: NOW_UTC)


def make_user(role="consumer", name="小明"):
    n = next(_seq)
    user = User(email=f"u{n}@example.com", role=role, display_name=name, password_hash="x")
    db.session.add(user)
    db.session.flush()
    return user


def make_store(name="晨光麵包坊"):
    owner = make_user("merchant", f"{name}店長")
    store = Store(owner_id=owner.id, name=name, address="台中市沙鹿區", lat=24.2, lng=120.5)
    db.session.add(store)
    db.session.flush()
    return store


def make_listing(store, original=80, price=40, weight=0.4):
    n = next(_seq)
    listing = Listing(
        store_id=store.id,
        title=f"商品{n}",
        category="bakery",
        original_price=original,
        discount_price=price,
        quantity=5,
        weight_kg=weight,
        pickup_start=NOW_UTC,
        pickup_end=NOW_UTC + timedelta(hours=2),
    )
    db.session.add(listing)
    db.session.flush()
    return listing


def make_order(user, listing, quantity=1, status="completed", completed_at=NOW_UTC, **snap):
    n = next(_seq)
    order = Order(
        user_id=user.id,
        listing_id=listing.id,
        quantity=quantity,
        status=status,
        verify_code=f"CODE{n:04d}",
        created_at=NOW_UTC - timedelta(days=1),
        completed_at=completed_at if status == "completed" else None,
        unit_price=snap.get("unit_price", listing.discount_price),
        unit_original_price=snap.get("unit_original_price", listing.original_price),
        unit_weight_kg=snap.get("unit_weight_kg", listing.weight_kg),
    )
    db.session.add(order)
    db.session.flush()
    return order


def auth(user):
    from app.auth import create_token

    return {"Authorization": f"Bearer {create_token(user)}"}


def get(client, path, **kw):
    resp = client.get(path, **kw)
    return resp.status_code, resp.get_json()


# ---------- overview ----------


def test_overview_empty_does_not_error(client):
    status, body = get(client, "/api/stats/overview")
    assert status == 200
    assert body["meals"] == 0
    assert body["weight_kg"] == 0
    assert body["saved_ntd"] == 0
    assert body["co2e_kg"] == 0
    assert body["stores"] == 0
    assert set(body["factor"]) == {"co2e_per_kg", "source", "source_url", "assumption"}
    assert body["factor"]["co2e_per_kg"] == CO2E_PER_KG


def test_overview_counts_only_completed(client):
    store = make_store()
    listing = make_listing(store, original=80, price=40, weight=0.4)
    user = make_user()
    make_order(user, listing, quantity=2, status="completed")
    make_order(user, listing, quantity=3, status="reserved")
    make_order(user, listing, quantity=4, status="cancelled")
    db.session.commit()

    _, body = get(client, "/api/stats/overview")
    assert body["meals"] == 2
    assert body["weight_kg"] == 0.8
    assert body["saved_ntd"] == 2 * (80 - 40)
    assert body["co2e_kg"] == round(0.8 * CO2E_PER_KG, 2)
    assert body["stores"] == 1


def test_overview_uses_order_snapshot_not_current_listing(client):
    store = make_store()
    listing = make_listing(store, original=80, price=40, weight=0.4)
    make_order(make_user(), listing, quantity=1)
    db.session.commit()

    # 之後商家改價、改重量，不影響已完成訂單的統計
    listing.original_price = 500
    listing.discount_price = 10
    listing.weight_kg = 9.9
    db.session.commit()

    _, body = get(client, "/api/stats/overview")
    assert body["saved_ntd"] == 40
    assert body["weight_kg"] == 0.4
    assert body["co2e_kg"] == 1.08


def test_overview_precision_two_decimals(client):
    store = make_store()
    listing = make_listing(store, weight=0.333)
    make_order(make_user(), listing, quantity=3)  # 0.999 kg
    db.session.commit()

    _, body = get(client, "/api/stats/overview")
    assert body["weight_kg"] == 1.0
    # CO2e 以未四捨五入的重量計算：0.999 * 2.7 = 2.6973 → 2.7
    assert body["co2e_kg"] == 2.7
    assert body["meals"] == 3


# ---------- trend ----------


def test_trend_empty_fills_zero_for_default_7_days(client):
    status, body = get(client, "/api/stats/trend")
    assert status == 200
    items = body["items"]
    assert [i["date"] for i in items] == [f"2026-11-{d}" for d in (28, 29, 30)] + [
        f"2026-12-0{d}" for d in (1, 2, 3, 4)
    ]
    assert all(i["meals"] == 0 and i["weight_kg"] == 0 and i["co2e_kg"] == 0 for i in items)
    assert set(items[0]) == {"date", "meals", "weight_kg", "co2e_kg"}


def test_trend_groups_by_taipei_day_boundary(client):
    store = make_store()
    listing = make_listing(store, weight=0.5)
    user = make_user()
    # UTC 12-03 15:59 = Taipei 12-03 23:59 → 12-03
    make_order(user, listing, quantity=1, completed_at=datetime(2026, 12, 3, 15, 59))
    # UTC 12-03 16:00 = Taipei 12-04 00:00 → 12-04
    make_order(user, listing, quantity=2, completed_at=datetime(2026, 12, 3, 16, 0))
    # UTC 12-04 03:00 = Taipei 12-04 11:00 → 12-04
    make_order(user, listing, quantity=1, completed_at=datetime(2026, 12, 4, 3, 0))
    db.session.commit()

    _, body = get(client, "/api/stats/trend?days=3")
    by_date = {i["date"]: i for i in body["items"]}
    assert list(by_date) == ["2026-12-02", "2026-12-03", "2026-12-04"]
    assert by_date["2026-12-02"]["meals"] == 0
    assert by_date["2026-12-03"]["meals"] == 1
    assert by_date["2026-12-04"]["meals"] == 3
    assert by_date["2026-12-04"]["weight_kg"] == 1.5
    assert by_date["2026-12-04"]["co2e_kg"] == round(1.5 * CO2E_PER_KG, 2)


def test_trend_window_excludes_outside_and_non_completed(client):
    store = make_store()
    listing = make_listing(store)
    user = make_user()
    make_order(user, listing, quantity=1, completed_at=datetime(2026, 12, 1, 4, 0))  # 視窗內
    make_order(user, listing, quantity=7, completed_at=datetime(2026, 11, 20, 4, 0))  # 視窗前
    make_order(user, listing, quantity=7, completed_at=datetime(2026, 12, 5, 4, 0))  # 未來
    make_order(user, listing, quantity=7, status="reserved")
    make_order(user, listing, quantity=7, status="cancelled")
    db.session.commit()

    _, body = get(client, "/api/stats/trend?days=7")
    assert sum(i["meals"] for i in body["items"]) == 1
    assert len(body["items"]) == 7


@pytest.mark.parametrize("days", ["0", "91", "-1", "abc", "1.5"])
def test_trend_days_out_of_range_400(client, days):
    status, body = get(client, f"/api/stats/trend?days={days}")
    assert status == 400
    assert body["error"]["code"] == "validation_error"


@pytest.mark.parametrize("days,expected", [("1", 1), ("90", 90)])
def test_trend_days_bounds_ok(client, days, expected):
    status, body = get(client, f"/api/stats/trend?days={days}")
    assert status == 200
    assert len(body["items"]) == expected
    assert body["items"][-1]["date"] == "2026-12-04"


# ---------- stores-ranking ----------


def test_ranking_empty(client):
    status, body = get(client, "/api/stats/stores-ranking")
    assert status == 200
    assert body == {"items": []}


def test_ranking_sorted_by_meals_desc_and_only_completed(client):
    a, b, c = make_store("A店"), make_store("B店"), make_store("C店")
    la, lb, lc = make_listing(a, weight=0.5), make_listing(b, weight=0.25), make_listing(c)
    user = make_user()
    make_order(user, la, quantity=2)
    make_order(user, lb, quantity=3)
    make_order(user, lb, quantity=2)
    make_order(user, lc, quantity=9, status="reserved")  # C 沒有 completed → 不上榜
    make_order(user, lc, quantity=9, status="cancelled")
    db.session.commit()

    status, body = get(client, "/api/stats/stores-ranking")
    assert status == 200
    items = body["items"]
    assert [i["store"]["name"] for i in items] == ["B店", "A店"]
    assert items[0] == {
        "store": {"id": b.id, "name": "B店"},
        "meals": 5,
        "weight_kg": 1.25,
        "co2e_kg": round(1.25 * CO2E_PER_KG, 2),
    }
    assert items[1]["meals"] == 2 and items[1]["weight_kg"] == 1.0


def test_ranking_tie_breaks_by_store_id_and_respects_limit(client):
    stores = [make_store(f"店{i}") for i in range(3)]
    user = make_user()
    for s in stores:
        make_order(user, make_listing(s), quantity=2)
    db.session.commit()

    _, body = get(client, "/api/stats/stores-ranking")
    assert [i["store"]["id"] for i in body["items"]] == [s.id for s in stores]

    _, body = get(client, "/api/stats/stores-ranking?limit=2")
    assert [i["store"]["id"] for i in body["items"]] == [stores[0].id, stores[1].id]


@pytest.mark.parametrize("limit", ["0", "101", "x"])
def test_ranking_limit_invalid_400(client, limit):
    status, body = get(client, f"/api/stats/stores-ranking?limit={limit}")
    assert status == 400
    assert body["error"]["code"] == "validation_error"


# ---------- me ----------


def test_me_requires_login(client):
    status, body = get(client, "/api/stats/me")
    assert status == 401
    assert body["error"]["code"] == "unauthorized"


def test_me_consumer_counts_only_own_completed(client):
    store = make_store()
    listing = make_listing(store, original=100, price=60, weight=0.5)
    me, other = make_user(), make_user()
    make_order(me, listing, quantity=2)
    make_order(me, listing, quantity=1)
    make_order(me, listing, quantity=4, status="reserved")
    make_order(me, listing, quantity=5, status="cancelled")
    make_order(other, listing, quantity=3)
    db.session.commit()

    status, body = get(client, "/api/stats/me", headers=auth(me))
    assert status == 200
    assert body == {
        "meals": 3,
        "weight_kg": 1.5,
        "saved_ntd": 3 * 40,
        "co2e_kg": round(1.5 * CO2E_PER_KG, 2),
        "orders_completed": 2,
        "orders_reserved": 1,
    }


def test_me_empty_user_all_zero(client):
    user = make_user()
    db.session.commit()
    status, body = get(client, "/api/stats/me", headers=auth(user))
    assert status == 200
    assert body == {
        "meals": 0,
        "weight_kg": 0,
        "saved_ntd": 0,
        "co2e_kg": 0,
        "orders_completed": 0,
        "orders_reserved": 0,
    }


def test_me_merchant_allowed_returns_own_orders_stats_zero(client):
    store = make_store()
    listing = make_listing(store)
    make_order(make_user(), listing, quantity=3)  # 別人在自己店取餐，不算商家的個人成就
    merchant = db.session.get(User, store.owner_id)
    db.session.commit()

    status, body = get(client, "/api/stats/me", headers=auth(merchant))
    assert status == 200
    assert body["meals"] == 0 and body["orders_completed"] == 0


# ---------- seed 資料 ----------


def test_seed_data_gives_reasonable_numbers(client):
    # seed 的歷史訂單以 utcnow() 為基準；凍結時間與 seed 的 now 一致
    seed_database(reset=True, now=NOW_UTC)

    _, ov = get(client, "/api/stats/overview")
    assert ov["meals"] >= 40  # 10 日 × 4 筆 × 1~3 份
    assert ov["weight_kg"] > 0
    assert ov["saved_ntd"] > 0
    assert ov["co2e_kg"] == pytest.approx(ov["weight_kg"] * CO2E_PER_KG, abs=0.05)
    assert ov["stores"] == 8

    _, tr = get(client, "/api/stats/trend?days=7")
    assert len(tr["items"]) == 7
    assert sum(i["meals"] for i in tr["items"]) > 0

    _, rk = get(client, "/api/stats/stores-ranking")
    meals = [i["meals"] for i in rk["items"]]
    assert meals == sorted(meals, reverse=True)
    assert 0 < len(meals) <= 10
