"""並行下單測試：多執行緒同時搶同一商品，驗證不超賣、庫存不為負、核銷碼不重複。

使用檔案型 SQLite（每個執行緒的請求各自一條連線），並把 SQLite busy timeout 調高，
讓寫入互相等待而不是直接丟 "database is locked"。
"""

from concurrent.futures import ThreadPoolExecutor

import pytest
from factories import auth, make_listing, make_store, make_user
from sqlalchemy import func

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Listing, Order


@pytest.fixture
def conc_app(tmp_path):
    class Config(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'concurrency.db'}"
        SQLALCHEMY_ENGINE_OPTIONS = {"connect_args": {"timeout": 60}}

    app = create_app(Config)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def _race(app, headers_list, listing_id, quantity):
    def worker(headers):
        # 每個請求在自己的執行緒、自己的 app context／session／連線
        resp = app.test_client().post(
            "/api/orders", json={"listing_id": listing_id, "quantity": quantity}, headers=headers
        )
        return resp.status_code, resp.get_json()

    with ThreadPoolExecutor(max_workers=len(headers_list)) as pool:
        return list(pool.map(worker, headers_list))


@pytest.mark.parametrize("stock,workers,qty", [(10, 40, 1), (7, 30, 2), (1, 50, 1)])
def test_concurrent_orders_never_oversell(conc_app, stock, workers, qty):
    store = make_store("m@example.com")
    listing = make_listing(store, quantity=stock)
    listing_id = listing.id
    users = [make_user(f"c{i}@example.com") for i in range(workers)]
    headers = [auth(u) for u in users]

    results = _race(conc_app, headers, listing_id, qty)

    statuses = [s for s, _ in results]
    assert set(statuses) <= {201, 409}, results
    for status, body in results:
        if status == 409:
            assert body["error"]["code"] == "sold_out"
    ok = statuses.count(201)

    db.session.remove()
    ordered = db.session.query(func.coalesce(func.sum(Order.quantity), 0)).scalar()
    final = db.session.get(Listing, listing_id).quantity
    assert ok == db.session.query(Order).count()
    assert ordered <= stock
    assert ordered == ok * qty
    assert final >= 0
    assert final == stock - ordered
    # 搶得到的次數應是 floor(stock / qty)（需求量大於庫存時）
    assert ok == min(workers, stock // qty)
    codes = [c for (c,) in db.session.query(Order.verify_code).all()]
    assert len(codes) == len(set(codes))


def test_concurrent_cancel_adds_stock_back_once(conc_app):
    store = make_store("m@example.com")
    listing = make_listing(store, quantity=5)
    listing_id = listing.id
    user = make_user("c@example.com")
    h = auth(user)
    order_id = (
        conc_app.test_client()
        .post("/api/orders", json={"listing_id": listing_id, "quantity": 3}, headers=h)
        .get_json()["id"]
    )

    def cancel(_):
        return conc_app.test_client().post(f"/api/orders/{order_id}/cancel", headers=h).status_code

    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = list(pool.map(cancel, range(20)))

    assert statuses.count(200) == 1 and statuses.count(409) == 19
    db.session.remove()
    assert db.session.get(Listing, listing_id).quantity == 5


def test_concurrent_verify_credits_co2_once(conc_app):
    store = make_store("m@example.com")
    listing = make_listing(store, quantity=5, weight_kg=0.5)
    user = make_user("c@example.com")
    code = (
        conc_app.test_client()
        .post("/api/orders", json={"listing_id": listing.id, "quantity": 2}, headers=auth(user))
        .get_json()["verify_code"]
    )
    mh, user_id = auth(store.owner), user.id

    def verify(_):
        return (
            conc_app.test_client()
            .post("/api/merchant/orders/verify", json={"verify_code": code}, headers=mh)
            .status_code
        )

    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = list(pool.map(verify, range(20)))

    assert statuses.count(200) == 1 and statuses.count(409) == 19
    db.session.remove()
    from app.models import User

    assert db.session.get(User, user_id).total_co2_saved == pytest.approx(2 * 0.5 * 2.7)
