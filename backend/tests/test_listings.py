from datetime import timedelta

from factories import auth, make_listing, make_store, make_user

from app.models import utcnow


def _titles(resp):
    return [x["title"] for x in resp.get_json()["items"]]


def test_distance_sort_and_distance_field(client):
    near = make_store("a@example.com", "近店", 24.2262, 120.5801)
    far = make_store("b@example.com", "遠店", 24.2400, 120.6000)
    make_listing(far, title="遠的")
    make_listing(near, title="近的")
    resp = client.get("/api/listings?lat=24.226&lng=120.580")
    assert resp.status_code == 200
    body = resp.get_json()
    assert [x["title"] for x in body["items"]] == ["近的", "遠的"]
    assert body["total"] == 2
    assert body["items"][0]["distance_km"] < body["items"][1]["distance_km"]
    assert body["items"][0]["store"]["name"] == "近店"


def test_no_coords_sorts_by_pickup_end_without_distance(client):
    store = make_store()
    now = utcnow()
    make_listing(store, title="晚", pickup_end=now + timedelta(hours=5))
    make_listing(store, title="早", pickup_end=now + timedelta(hours=1))
    resp = client.get("/api/listings")
    assert _titles(resp) == ["早", "晚"]
    assert all("distance_km" not in x for x in resp.get_json()["items"])
    # sort=distance 但沒座標：同樣退回取餐結束時間
    assert _titles(client.get("/api/listings?sort=distance")) == ["早", "晚"]


def test_category_filter_repeated_and_comma(client):
    store = make_store()
    make_listing(store, title="麵包", category="bakery")
    make_listing(store, title="便當", category="bento")
    make_listing(store, title="飲料", category="drink")
    assert set(_titles(client.get("/api/listings?category=bakery&category=drink"))) == {
        "麵包",
        "飲料",
    }
    assert set(_titles(client.get("/api/listings?category=bento,drink"))) == {"便當", "飲料"}
    assert client.get("/api/listings?category=nope").status_code == 400


def test_price_filter_and_sort_by_price(client):
    store = make_store()
    make_listing(store, title="便宜", discount_price=20, original_price=50)
    make_listing(store, title="中", discount_price=50, original_price=90)
    make_listing(store, title="貴", discount_price=90, original_price=150)
    assert _titles(client.get("/api/listings?min_price=30&max_price=60")) == ["中"]
    assert _titles(client.get("/api/listings?sort=price")) == ["便宜", "中", "貴"]
    assert client.get("/api/listings?sort=bogus").status_code == 400


def test_only_available_default_and_off(client):
    store = make_store()
    now = utcnow()
    make_listing(store, title="可訂")
    make_listing(store, title="售完", quantity=0)
    make_listing(store, title="過期", pickup_end=now - timedelta(minutes=1))
    make_listing(store, title="下架", is_active=False)
    assert _titles(client.get("/api/listings")) == ["可訂"]
    assert _titles(client.get("/api/listings?only_available=1")) == ["可訂"]
    resp = client.get("/api/listings?only_available=0")
    # 售完、過期仍可見；已下架的公開查詢一律不顯示
    assert set(_titles(resp)) == {"可訂", "售完", "過期"}


def test_radius_limit_and_validation(client):
    near = make_store("a@example.com", "近店", 24.2262, 120.5801)
    far = make_store("b@example.com", "遠店", 24.30, 120.70)
    make_listing(near, title="近")
    make_listing(far, title="遠")
    assert _titles(client.get("/api/listings?lat=24.226&lng=120.58&radius_km=2")) == ["近"]
    body = client.get("/api/listings?limit=1").get_json()
    assert len(body["items"]) == 1 and body["total"] == 2
    assert len(client.get("/api/listings?limit=1000").get_json()["items"]) == 2
    for bad in ("limit=0", "limit=x", "lat=24", "lat=x&lng=1", "lat=99&lng=0", "min_price=a"):
        resp = client.get(f"/api/listings?{bad}")
        assert resp.status_code == 400, bad
        assert resp.get_json()["error"]["code"] == "validation_error"


def test_listing_detail_visibility(client):
    store = make_store()
    other = make_store("o@example.com", "別店")
    consumer = make_user("c@example.com")
    hidden = make_listing(store, is_active=False)
    soldout = make_listing(store, quantity=0)
    assert client.get(f"/api/listings/{soldout.id}").status_code == 200  # 售完也能看
    assert client.get("/api/listings/9999").status_code == 404
    assert client.get(f"/api/listings/{hidden.id}").status_code == 404
    assert client.get(f"/api/listings/{hidden.id}", headers=auth(consumer)).status_code == 404
    assert client.get(f"/api/listings/{hidden.id}", headers=auth(other.owner)).status_code == 404
    resp = client.get(f"/api/listings/{hidden.id}", headers=auth(store.owner))
    assert resp.status_code == 200 and resp.get_json()["is_active"] is False
    bad = {"Authorization": "Bearer garbage"}
    assert client.get(f"/api/listings/{soldout.id}", headers=bad).status_code == 200


def test_stores_and_categories(client):
    a = make_store("a@example.com", "A店")
    make_store("b@example.com", "B店")
    make_listing(a, quantity=3)
    make_listing(a, quantity=2)
    make_listing(a, quantity=9, is_active=False)
    make_listing(a, quantity=0)
    make_listing(a, quantity=7, pickup_end=utcnow() - timedelta(minutes=1))
    items = {s["name"]: s for s in client.get("/api/stores").get_json()["items"]}
    assert items["A店"]["available_portions"] == 5 and items["A店"]["listing_count"] == 2
    assert items["B店"]["available_portions"] == 0 and items["B店"]["listing_count"] == 0
    cats = client.get("/api/categories").get_json()["items"]
    assert cats[0] == {"key": "bakery", "label": "麵包烘焙"} and len(cats) == 5
