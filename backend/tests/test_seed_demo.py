"""Seed 健檢：seed 之後的資料要足以支撐 Demo 主線（地圖、類別、售完／下架、趨勢圖）。"""

from datetime import datetime, timedelta

import pytest

from app.constants import CATEGORIES
from app.models import Listing, Order
from app.seed import seed_database

CAMPUS = (24.226, 120.580)
MAP_RADIUS_KM = 2  # Demo 地圖初始視野


@pytest.fixture
def seeded(client):
    seed_database(reset=True)
    return client


def test_enough_stores_with_bookable_listings_in_map_range(seeded):
    resp = seeded.get(
        f"/api/listings?lat={CAMPUS[0]}&lng={CAMPUS[1]}&radius_km={MAP_RADIUS_KM}&limit=100"
    )
    assert resp.status_code == 200
    items = resp.get_json()["items"]
    stores = {li["store"]["id"] for li in items}
    assert len(stores) >= 6
    assert all(li["distance_km"] <= MAP_RADIUS_KM for li in items)

    # /api/stores 的「可預訂」統計與查詢一致
    listed = seeded.get("/api/stores").get_json()["items"]
    with_stock = [s for s in listed if s["listing_count"] > 0 and s["available_portions"] > 0]
    assert len(with_stock) >= 6


def test_every_category_has_a_bookable_listing(seeded):
    items = seeded.get("/api/listings?limit=100").get_json()["items"]
    available = {li["category"] for li in items}
    assert available == set(CATEGORIES)  # 含 blindbox


def test_has_sold_out_and_inactive_listings(seeded):
    sold_out = Listing.query.filter(Listing.is_active.is_(True), Listing.quantity == 0).all()
    inactive = Listing.query.filter(Listing.is_active.is_(False)).all()
    assert len(sold_out) >= 1
    assert len(inactive) >= 1

    # 公開查詢預設看不到售完與下架的商品；only_available=0 只多出售完者（下架一律不公開）
    default_ids = {li["id"] for li in seeded.get("/api/listings?limit=100").get_json()["items"]}
    assert not default_ids & {li.id for li in sold_out + inactive}
    everything = seeded.get("/api/listings?only_available=0&limit=100").get_json()["items"]
    all_ids = {li["id"] for li in everything}
    assert {li.id for li in sold_out} <= all_ids
    assert not all_ids & {li.id for li in inactive}


def test_trend_has_data_every_day_for_last_7_days(seeded):
    items = seeded.get("/api/stats/trend?days=7").get_json()["items"]
    assert len(items) == 7
    assert all(day["meals"] > 0 and day["weight_kg"] > 0 and day["co2e_kg"] > 0 for day in items)


@pytest.mark.usefixtures("app")
@pytest.mark.parametrize("hour_utc", range(0, 24, 3))
def test_trend_covers_every_day_whenever_seeded(hour_utc):
    """不論幾點執行 seed（含 Asia/Taipei 剛過午夜），近 7 個台北日都要有已完成訂單。"""
    now = datetime(2026, 12, 4, hour_utc, 17)
    seed_database(reset=True, now=now)
    today = (now + timedelta(hours=8)).date()
    days = {(o.completed_at + timedelta(hours=8)).date() for o in Order.query}
    expected = {today - timedelta(days=i) for i in range(7)}
    assert expected <= days
    assert all(o.completed_at <= now for o in Order.query)
