"""Demo 主線端到端測試：seed → 消費者預訂 → 商家核銷 → 儀表板數字變化。

全程只走 HTTP（Flask test client），只有「預期值」會直接讀資料庫，
用來精確比對 API 回傳的四捨五入結果。
"""

import pytest

from app.constants import CO2E_PER_KG
from app.extensions import db
from app.models import Order
from app.seed import DEMO_PASSWORD, seed_database

CAMPUS = (24.226, 120.580)  # 靜宜大學附近
STORE_COUNT = 8
RESERVE_QTY = 2


@pytest.fixture
def demo(client):
    seed_database(reset=True)
    return client


def login(client, email):
    resp = client.post("/api/auth/login", json={"email": email, "password": DEMO_PASSWORD})
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    return {"Authorization": f"Bearer {body['token']}"}, body["user"]


def true_completed_totals():
    """資料庫中 completed 訂單的未四捨五入合計：(份數, 重量 kg, 節省 NTD)。"""
    orders = Order.query.filter_by(status="completed").all()
    meals = sum(o.quantity for o in orders)
    weight = sum(o.quantity * o.unit_weight_kg for o in orders)
    saved = sum(o.quantity * (o.unit_original_price - o.unit_price) for o in orders)
    return meals, weight, saved


def test_demo_main_flow(demo):
    client = demo

    # 1. 消費者登入，查附近商品（帶座標）
    consumer_h, consumer = login(client, "consumer1@example.com")
    assert consumer["role"] == "consumer"

    resp = client.get(f"/api/listings?lat={CAMPUS[0]}&lng={CAMPUS[1]}")
    assert resp.status_code == 200
    body = resp.get_json()
    items = body["items"]
    assert body["total"] == len(items) >= 15
    assert all("distance_km" in li and li["quantity"] > 0 for li in items)
    distances = [li["distance_km"] for li in items]
    assert distances == sorted(distances)  # 預設依距離由近到遠
    assert len({li["store"]["id"] for li in items}) >= 6

    toast = next(li for li in items if li["title"] == "當日鮮奶吐司")
    stock_before = toast["quantity"]
    assert stock_before >= RESERVE_QTY + 1

    # 儀表板「之前」的數字
    overview0 = client.get("/api/stats/overview").get_json()
    assert overview0["stores"] == STORE_COUNT
    t_meals0, t_weight0, t_saved0 = true_completed_totals()
    assert overview0["meals"] == t_meals0
    assert overview0["weight_kg"] == round(t_weight0, 2)
    assert overview0["co2e_kg"] == round(t_weight0 * CO2E_PER_KG, 2)
    me0 = client.get("/api/stats/me", headers=consumer_h).get_json()

    # 2. 預訂 → 庫存減少、訂單出現核銷碼
    resp = client.post(
        "/api/orders", json={"listing_id": toast["id"], "quantity": RESERVE_QTY}, headers=consumer_h
    )
    assert resp.status_code == 201, resp.get_json()
    order = resp.get_json()
    assert order["status"] == "reserved"
    assert order["quantity"] == RESERVE_QTY
    code = order["verify_code"]
    assert len(code) == 8

    detail = client.get(f"/api/listings/{toast['id']}").get_json()
    assert detail["quantity"] == stock_before - RESERVE_QTY

    mine = client.get("/api/orders/mine", headers=consumer_h).get_json()["items"]
    mine_order = next(o for o in mine if o["id"] == order["id"])
    assert mine_order["verify_code"] == code
    assert mine_order["status"] == "reserved"
    assert mine_order["listing"]["title"] == "當日鮮奶吐司"

    # 預訂（尚未核銷）不應改變儀表板
    assert client.get("/api/stats/overview").get_json()["meals"] == overview0["meals"]

    # 3. 商家登入（晨光麵包坊），待取餐清單看到該筆
    merchant_h, merchant = login(client, "merchant1@example.com")
    assert merchant["role"] == "merchant"
    pending = client.get("/api/merchant/orders", headers=merchant_h).get_json()["items"]
    pending_order = next(o for o in pending if o["id"] == order["id"])
    assert pending_order["verify_code"] == code
    assert pending_order["user"]["display_name"] == consumer["display_name"]

    # 4. 核銷（容忍大小寫與前後空白）
    resp = client.post(
        "/api/merchant/orders/verify",
        json={"verify_code": f"  {code.lower()} "},
        headers=merchant_h,
    )
    assert resp.status_code == 200, resp.get_json()
    done = resp.get_json()
    assert done["id"] == order["id"]
    assert done["status"] == "completed"
    assert done["completed_at"]

    # 待取餐清單不再有它；庫存維持預訂後的數量
    pending = client.get("/api/merchant/orders", headers=merchant_h).get_json()["items"]
    assert order["id"] not in [o["id"] for o in pending]
    detail = client.get(f"/api/listings/{toast['id']}").get_json()
    assert detail["quantity"] == stock_before - RESERVE_QTY

    # 5. 儀表板數字：份數／重量／節省金額／減碳精確增加
    added_weight = RESERVE_QTY * toast["weight_kg"]
    added_saved = RESERVE_QTY * (toast["original_price"] - toast["discount_price"])
    t_meals1, t_weight1, t_saved1 = true_completed_totals()
    assert t_meals1 - t_meals0 == RESERVE_QTY
    assert t_weight1 - t_weight0 == pytest.approx(added_weight)
    assert t_saved1 - t_saved0 == added_saved

    overview1 = client.get("/api/stats/overview").get_json()
    assert overview1["meals"] - overview0["meals"] == RESERVE_QTY
    assert overview1["saved_ntd"] - overview0["saved_ntd"] == added_saved
    assert overview1["weight_kg"] == round(t_weight1, 2)
    assert overview1["co2e_kg"] == round(t_weight1 * CO2E_PER_KG, 2)
    # 差值（四捨五入後的兩個值相減）與預期相差不超過 0.01
    assert overview1["weight_kg"] - overview0["weight_kg"] == pytest.approx(added_weight, abs=0.011)
    assert overview1["co2e_kg"] - overview0["co2e_kg"] == pytest.approx(
        added_weight * CO2E_PER_KG, abs=0.011
    )
    assert overview1["stores"] == STORE_COUNT

    # 6. 個人成就與使用者 total_co2_saved 一致
    me1 = client.get("/api/stats/me", headers=consumer_h).get_json()
    assert me1["meals"] - me0["meals"] == RESERVE_QTY
    assert me1["orders_completed"] - me0["orders_completed"] == 1
    assert me1["orders_reserved"] == me0["orders_reserved"]
    user_now = client.get("/api/auth/me", headers=consumer_h).get_json()["user"]
    assert user_now["total_co2_saved"] == pytest.approx(me1["co2e_kg"], abs=0.011)
    assert user_now["total_co2_saved"] - consumer["total_co2_saved"] == pytest.approx(
        added_weight * CO2E_PER_KG
    )

    # 7. 同一核銷碼再核銷 → 409，數字不變
    resp = client.post(
        "/api/merchant/orders/verify", json={"verify_code": code}, headers=merchant_h
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "conflict"
    assert client.get("/api/stats/overview").get_json()["meals"] == overview1["meals"]

    # 8. 取消另一筆訂單 → 庫存回補，儀表板不變
    other = next(li for li in items if li["id"] != toast["id"] and li["quantity"] >= 2)
    resp = client.post(
        "/api/orders", json={"listing_id": other["id"], "quantity": 2}, headers=consumer_h
    )
    assert resp.status_code == 201
    other_order = resp.get_json()
    other_url = f"/api/listings/{other['id']}"
    assert client.get(other_url).get_json()["quantity"] == other["quantity"] - 2

    resp = client.post(f"/api/orders/{other_order['id']}/cancel", headers=consumer_h)
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "cancelled"
    assert client.get(other_url).get_json()["quantity"] == other["quantity"]

    # 已取消的訂單不能再取消或核銷，庫存不會重複回補
    assert (
        client.post(f"/api/orders/{other_order['id']}/cancel", headers=consumer_h).status_code
        == 409
    )
    assert client.get(other_url).get_json()["quantity"] == other["quantity"]
    other_store_h = merchant_h if other["store"]["id"] == toast["store"]["id"] else None
    if other_store_h:
        resp = client.post(
            "/api/merchant/orders/verify",
            json={"verify_code": other_order["verify_code"]},
            headers=other_store_h,
        )
        assert resp.status_code == 409

    overview2 = client.get("/api/stats/overview").get_json()
    assert overview2["meals"] == overview1["meals"]
    assert overview2["weight_kg"] == overview1["weight_kg"]
    db.session.rollback()


def test_trend_shows_today_after_verify(demo):
    """核銷後，今日趨勢的份數增加（日期以 Asia/Taipei 為界）。"""
    client = demo
    consumer_h, _ = login(client, "consumer2@example.com")
    merchant_h, _ = login(client, "merchant1@example.com")

    def today_meals():
        items = client.get("/api/stats/trend?days=7").get_json()["items"]
        assert len(items) == 7
        return items[-1]["meals"]

    before = today_meals()
    listings = client.get("/api/listings").get_json()["items"]
    listing = next(li for li in listings if li["title"] == "奶油菠蘿麵包")
    order = client.post(
        "/api/orders", json={"listing_id": listing["id"], "quantity": 1}, headers=consumer_h
    ).get_json()
    resp = client.post(
        "/api/merchant/orders/verify",
        json={"verify_code": order["verify_code"]},
        headers=merchant_h,
    )
    assert resp.status_code == 200
    assert today_meals() == before + 1
