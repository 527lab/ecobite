from math import asin, cos, radians, sin, sqrt

from app.constants import CATEGORIES, CO2E_PER_KG
from app.extensions import db
from app.models import Listing, Order, Store, User, utcnow
from app.seed import DEMO_PASSWORD, seed_database

CAMPUS = (24.226, 120.580)


def haversine_km(lat1, lng1, lat2, lng2):
    dlat, dlng = radians(lat2 - lat1), radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return 2 * 6371 * asin(sqrt(a))


def counts():
    return {m.__name__: db.session.query(m).count() for m in (User, Store, Listing, Order)}


def test_seed_contents(app):
    result = seed_database(reset=True)
    assert not result["skipped"]

    assert db.session.query(Store).count() == 8
    assert 18 <= db.session.query(Listing).count() <= 22
    assert User.query.filter_by(role="consumer").count() == 3
    # 3 個可登入的示範商家（其餘店家的商家帳號隨機密碼，不可登入）
    demo_merchants = [
        u for u in User.query.filter_by(role="merchant") if u.check_password(DEMO_PASSWORD)
    ]
    assert 2 <= len(demo_merchants) <= 3
    # 每間店恰好一個商家
    assert len({s.owner_id for s in Store.query}) == 8

    for store in Store.query:
        assert haversine_km(*CAMPUS, store.lat, store.lng) <= 1.5

    categories = {li.category for li in Listing.query}
    assert categories <= set(CATEGORIES)
    assert {"bakery", "bento", "drink", "snack", "blindbox"} <= categories
    assert Listing.query.filter_by(category="blindbox").count() >= 1
    assert Listing.query.filter_by(quantity=0).count() >= 1  # 售完
    assert Listing.query.filter_by(is_active=False).count() >= 1  # 下架
    for li in Listing.query:
        assert 0 < li.discount_price < li.original_price
        assert li.weight_kg > 0
        assert li.pickup_end > li.pickup_start


def test_seed_has_unexpired_available_listings(app):
    seed_database(reset=True)
    now = utcnow()
    available = Listing.query.filter(
        Listing.is_active.is_(True), Listing.quantity > 0, Listing.pickup_end > now
    ).count()
    assert available >= 15


def test_seed_history_orders(app):
    seed_database(reset=True)
    orders = Order.query.all()
    assert len(orders) >= 30
    assert all(o.status == "completed" and o.completed_at for o in orders)
    assert all(o.unit_price and o.unit_original_price and o.unit_weight_kg for o in orders)
    assert len({o.verify_code for o in orders}) == len(orders)
    days = {o.completed_at.date() for o in orders}
    assert len(days) >= 7
    now = utcnow()
    assert all(o.completed_at <= now for o in orders)

    # 消費者累計減碳量 == 其 completed 訂單 Σ quantity × unit_weight_kg × 係數
    for user in User.query.filter_by(role="consumer"):
        expected = sum(
            o.quantity * o.unit_weight_kg * CO2E_PER_KG for o in orders if o.user_id == user.id
        )
        assert user.total_co2_saved > 0
        assert abs(user.total_co2_saved - expected) < 1e-6
    for user in User.query.filter_by(role="merchant"):
        assert user.total_co2_saved == 0


def test_seed_is_repeatable(app):
    seed_database(reset=True)
    first = counts()

    # 沒有 --reset：已有資料就略過，不重複建立
    assert seed_database()["skipped"] is True
    assert counts() == first

    # --reset：清空重建，資料量相同
    assert seed_database(reset=True)["skipped"] is False
    assert counts() == first


def test_seed_on_empty_db_without_reset(app):
    assert seed_database()["skipped"] is False
    assert db.session.query(Store).count() == 8


def test_seed_cli_and_demo_login(app):
    runner = app.test_cli_runner()
    result = runner.invoke(args=["seed", "--reset"])
    assert result.exit_code == 0, result.output
    assert "Seed 完成" in result.output
    result = runner.invoke(args=["seed"])
    assert result.exit_code == 0
    assert "略過" in result.output

    client = app.test_client()
    for email in (
        "merchant1@example.com",
        "merchant2@example.com",
        "merchant3@example.com",
        "consumer1@example.com",
        "consumer2@example.com",
        "consumer3@example.com",
    ):
        resp = client.post("/api/auth/login", json={"email": email, "password": DEMO_PASSWORD})
        assert resp.status_code == 200, email
        assert "password" not in resp.get_data(as_text=True)
    me = client.get(
        "/api/auth/me",
        headers={
            "Authorization": "Bearer "
            + client.post(
                "/api/auth/login",
                json={"email": "merchant1@example.com", "password": DEMO_PASSWORD},
            ).get_json()["token"]
        },
    )
    assert me.get_json()["store"]["name"]


def test_seeded_non_demo_merchants_cannot_login(app):
    seed_database(reset=True)
    client = app.test_client()
    resp = client.post(
        "/api/auth/login", json={"email": "shop4@example.com", "password": DEMO_PASSWORD}
    )
    assert resp.status_code == 401


def test_listing_serialization(app):
    seed_database(reset=True)
    li = Listing.query.first()
    data = li.to_dict()
    assert data["store"]["id"] == li.store_id
    assert "distance_km" not in data
    assert data["pickup_start"].endswith("Z")
    assert li.to_dict(distance_km=0.4217)["distance_km"] == 0.42
