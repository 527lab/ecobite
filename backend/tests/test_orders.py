from datetime import timedelta

import pytest
from factories import auth, make_listing, make_store, make_user

from app.constants import CO2E_PER_KG
from app.extensions import db
from app.models import Listing, Order, User, utcnow


@pytest.fixture
def world(app):
    store = make_store("m1@example.com", "我的店")
    other = make_store("m2@example.com", "別人的店")
    consumer = make_user("c1@example.com", name="小明")
    consumer2 = make_user("c2@example.com", name="小華")
    listing = make_listing(store, quantity=5, weight_kg=0.4, discount_price=40, original_price=80)
    return {
        "store": store,
        "other": other,
        "consumer": consumer,
        "consumer2": consumer2,
        "listing": listing,
        "h": auth(consumer),
        "h2": auth(consumer2),
        "mh": auth(store.owner),
        "oh": auth(other.owner),
    }


def _order(client, w, qty=1, listing=None, headers=None):
    return client.post(
        "/api/orders",
        json={"listing_id": (listing or w["listing"]).id, "quantity": qty},
        headers=headers or w["h"],
    )


def _stock(listing):
    db.session.expire_all()
    return db.session.get(Listing, listing.id).quantity


def test_create_order_decrements_stock_and_snapshots(client, world):
    resp = _order(client, world, 2)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["status"] == "reserved" and body["quantity"] == 2
    assert (body["unit_price"], body["unit_original_price"], body["unit_weight_kg"]) == (
        40,
        80,
        0.4,
    )
    assert body["completed_at"] is None and "user" not in body
    assert body["listing"]["store"]["name"] == "我的店"
    code = body["verify_code"]
    assert len(code) == 8 and code == code.upper()
    assert not set(code) & set("01OI")
    assert _stock(world["listing"]) == 3
    # 改價不影響已建立訂單的快照
    world["listing"].discount_price = 10
    db.session.commit()
    assert db.session.get(Order, body["id"]).unit_price == 40


def test_create_order_validation_and_auth(client, world):
    assert client.post("/api/orders", json={"listing_id": 1, "quantity": 1}).status_code == 401
    resp = _order(client, world, headers=world["mh"])
    assert resp.status_code == 403
    for qty in (0, 6, -1, "2", 1.5, None, True):
        resp = client.post(
            "/api/orders",
            json={"listing_id": world["listing"].id, "quantity": qty},
            headers=world["h"],
        )
        assert resp.status_code == 400, qty
    resp = client.post("/api/orders", json={"listing_id": "x", "quantity": 1}, headers=world["h"])
    assert resp.status_code == 400
    assert client.post("/api/orders", data="x", headers=world["h"]).status_code == 400
    resp = client.post("/api/orders", json={"listing_id": 9999, "quantity": 1}, headers=world["h"])
    assert resp.status_code == 404
    assert Order.query.count() == 0 and _stock(world["listing"]) == 5


def _assert_sold_out(resp):
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "sold_out"


def test_quantity_exceeds_stock_409(client, world):
    listing = make_listing(world["store"], quantity=2)
    _assert_sold_out(_order(client, world, 3, listing))
    assert Order.query.count() == 0 and _stock(listing) == 2
    assert _order(client, world, 2, listing).status_code == 201
    _assert_sold_out(_order(client, world, 1, listing))
    assert _stock(listing) == 0


def test_inactive_listing_409(client, world):
    listing = make_listing(world["store"], is_active=False)
    _assert_sold_out(_order(client, world, 1, listing))
    assert Order.query.count() == 0 and _stock(listing) == 5


def test_expired_pickup_window_409(client, world):
    listing = make_listing(world["store"], pickup_end=utcnow() - timedelta(minutes=1))
    _assert_sold_out(_order(client, world, 1, listing))
    assert Order.query.count() == 0 and _stock(listing) == 5


def test_verify_code_collision_retries_whole_transaction(client, world, monkeypatch):
    from app.services import orders as svc

    first = _order(client, world, 1).get_json()["verify_code"]
    codes = iter([first, first, "ZZZZ2222"])
    monkeypatch.setattr(svc, "generate_verify_code", lambda: next(codes))
    resp = _order(client, world, 1)
    assert resp.status_code == 201 and resp.get_json()["verify_code"] == "ZZZZ2222"
    # 撞碼重試時回滾的扣庫存不會殘留：共兩筆訂單、庫存 5-2
    assert Order.query.count() == 2 and _stock(world["listing"]) == 3


def test_orders_mine_newest_first_and_status_filter(client, world):
    first = _order(client, world, 1).get_json()
    second = _order(client, world, 1).get_json()
    _order(client, world, 1, headers=world["h2"])
    client.post(f"/api/orders/{first['id']}/cancel", headers=world["h"])
    items = client.get("/api/orders/mine", headers=world["h"]).get_json()["items"]
    assert [o["id"] for o in items] == [second["id"], first["id"]]
    only = client.get("/api/orders/mine?status=cancelled", headers=world["h"]).get_json()["items"]
    assert [o["id"] for o in only] == [first["id"]]
    assert client.get("/api/orders/mine?status=bogus", headers=world["h"]).status_code == 400
    assert client.get("/api/orders/mine", headers=world["mh"]).status_code == 403


def test_cancel_restores_stock_once(client, world):
    order = _order(client, world, 3).get_json()
    assert _stock(world["listing"]) == 2
    resp = client.post(f"/api/orders/{order['id']}/cancel", headers=world["h"])
    assert resp.status_code == 200 and resp.get_json()["status"] == "cancelled"
    assert _stock(world["listing"]) == 5
    again = client.post(f"/api/orders/{order['id']}/cancel", headers=world["h"])
    assert again.status_code == 409 and again.get_json()["error"]["code"] == "conflict"
    assert _stock(world["listing"]) == 5


def test_cancel_other_users_order_404_and_missing(client, world):
    order = _order(client, world, 1).get_json()
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=world["h2"]).status_code == 404
    assert client.post("/api/orders/9999/cancel", headers=world["h"]).status_code == 404
    assert _stock(world["listing"]) == 4


def test_cannot_cancel_completed(client, world):
    order = _order(client, world, 1).get_json()
    client.post(
        "/api/merchant/orders/verify",
        json={"verify_code": order["verify_code"]},
        headers=world["mh"],
    )
    resp = client.post(f"/api/orders/{order['id']}/cancel", headers=world["h"])
    assert resp.status_code == 409 and _stock(world["listing"]) == 4


def test_merchant_orders_list(client, world):
    a = _order(client, world, 1).get_json()
    b = _order(client, world, 1, headers=world["h2"]).get_json()
    elsewhere = make_listing(world["other"])
    _order(client, world, 1, elsewhere)
    items = client.get("/api/merchant/orders", headers=world["mh"]).get_json()["items"]
    assert [o["id"] for o in items] == [a["id"], b["id"]]  # created_at 升冪、只含自己店
    assert items[0]["user"] == {"id": world["consumer"].id, "display_name": "小明"}
    client.post(f"/api/orders/{a['id']}/cancel", headers=world["h"])
    left = client.get("/api/merchant/orders", headers=world["mh"]).get_json()["items"]
    assert [o["id"] for o in left] == [b["id"]]
    done = client.get("/api/merchant/orders?status=cancelled", headers=world["mh"]).get_json()
    assert [o["id"] for o in done["items"]] == [a["id"]]
    assert client.get("/api/merchant/orders?status=x", headers=world["mh"]).status_code == 400
    assert client.get("/api/merchant/orders", headers=world["h"]).status_code == 403


def test_verify_flow_and_co2(client, world):
    order = _order(client, world, 2).get_json()
    code = order["verify_code"]
    resp = client.post(
        "/api/merchant/orders/verify",
        json={"verify_code": f"  {code.lower()} "},  # 不分大小寫、去空白
        headers=world["mh"],
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "completed" and body["completed_at"].endswith("Z")
    assert body["user"]["display_name"] == "小明"
    db.session.expire_all()
    user = db.session.get(User, world["consumer"].id)
    assert user.total_co2_saved == pytest.approx(2 * 0.4 * CO2E_PER_KG)
    assert _stock(world["listing"]) == 3  # 完成不動庫存


def test_verify_errors(client, world):
    order = _order(client, world, 1).get_json()
    code = order["verify_code"]

    def post(c, h):
        return client.post("/api/merchant/orders/verify", json={"verify_code": c}, headers=h)

    assert post("ABCD2345", world["mh"]).status_code == 404  # 碼不存在
    assert post(code, world["oh"]).status_code == 404  # 別店的訂單
    assert post("", world["mh"]).status_code == 400
    assert post(5, world["mh"]).status_code == 400
    assert post(code, world["h"]).status_code == 403
    assert (
        client.post("/api/merchant/orders/verify", data="x", headers=world["mh"]).status_code == 400
    )
    assert post(code, world["mh"]).status_code == 200
    again = post(code, world["mh"])  # 已完成再核銷
    assert again.status_code == 409 and again.get_json()["error"]["code"] == "conflict"
    db.session.expire_all()
    assert db.session.get(User, world["consumer"].id).total_co2_saved == pytest.approx(0.4 * 2.7)


def test_verify_cancelled_409(client, world):
    order = _order(client, world, 1).get_json()
    client.post(f"/api/orders/{order['id']}/cancel", headers=world["h"])
    resp = client.post(
        "/api/merchant/orders/verify",
        json={"verify_code": order["verify_code"]},
        headers=world["mh"],
    )
    assert resp.status_code == 409
    db.session.expire_all()
    assert db.session.get(User, world["consumer"].id).total_co2_saved == 0


def test_complete_by_id(client, world):
    a = _order(client, world, 1).get_json()
    b = _order(client, world, 3).get_json()
    assert (
        client.post(f"/api/merchant/orders/{a['id']}/complete", headers=world["oh"]).status_code
        == 404
    )
    assert client.post("/api/merchant/orders/9999/complete", headers=world["mh"]).status_code == 404
    assert (
        client.post(f"/api/merchant/orders/{a['id']}/complete", headers=world["h"]).status_code
        == 403
    )
    for o in (a, b):
        resp = client.post(f"/api/merchant/orders/{o['id']}/complete", headers=world["mh"])
        assert resp.status_code == 200 and resp.get_json()["status"] == "completed"
    assert (
        client.post(f"/api/merchant/orders/{a['id']}/complete", headers=world["mh"]).status_code
        == 409
    )
    db.session.expire_all()
    # 累加：(1 + 3) 份 × 0.4 kg × 2.7
    assert db.session.get(User, world["consumer"].id).total_co2_saved == pytest.approx(
        4 * 0.4 * 2.7
    )
