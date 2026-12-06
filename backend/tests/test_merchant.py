from datetime import timedelta

import pytest
from factories import auth, make_listing, make_store, make_user

from app.extensions import db
from app.models import Listing, iso_z, utcnow


def _payload(**overrides):
    now = utcnow()
    data = {
        "title": "新品吐司",
        "description": "今日現烤",
        "category": "bakery",
        "original_price": 80,
        "discount_price": 40,
        "quantity": 3,
        "weight_kg": 0.4,
        "pickup_start": iso_z(now),
        "pickup_end": iso_z(now + timedelta(hours=2)),
    }
    data.update(overrides)
    return data


@pytest.fixture
def shop(app):
    store = make_store("m1@example.com", "我的店")
    other = make_store("m2@example.com", "別人的店")
    return store, other


def test_requires_merchant_role(client, shop):
    consumer = make_user("c@example.com")
    assert client.get("/api/merchant/store").status_code == 401
    resp = client.get("/api/merchant/store", headers=auth(consumer))
    assert resp.status_code == 403 and resp.get_json()["error"]["code"] == "forbidden"


def test_store_get_and_put(client, shop):
    store, _ = shop
    h = auth(store.owner)
    assert client.get("/api/merchant/store", headers=h).get_json()["name"] == "我的店"
    resp = client.put(
        "/api/merchant/store",
        json={"name": "新店名", "phone": "04-1234-5678", "lat": 24.3},
        headers=h,
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert (body["name"], body["phone"], body["lat"]) == ("新店名", "04-1234-5678", 24.3)
    for bad in ({"name": ""}, {"lat": 999}, {"lng": "x"}, {"address": 5}):
        resp = client.put("/api/merchant/store", json=bad, headers=h)
        assert resp.status_code == 400, bad
    assert client.put("/api/merchant/store", data="x", headers=h).status_code == 400


def test_create_listing(client, shop):
    store, _ = shop
    resp = client.post("/api/merchant/listings", json=_payload(), headers=auth(store.owner))
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["title"] == "新品吐司" and body["is_active"] is True and body["quantity"] == 3
    assert body["store"]["id"] == store.id
    # 帶時區偏移的時間會轉成 UTC
    resp = client.post(
        "/api/merchant/listings",
        json=_payload(
            pickup_start="2026-12-04T18:00:00+08:00", pickup_end="2026-12-04T20:00:00+08:00"
        ),
        headers=auth(store.owner),
    )
    assert resp.get_json()["pickup_start"] == "2026-12-04T10:00:00Z"


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": ""},
        {"category": "nope"},
        {"original_price": 0},
        {"discount_price": 80},  # 不低於原價
        {"discount_price": 100},
        {"discount_price": 0},
        {"quantity": -1},
        {"quantity": 1.5},
        {"quantity": True},
        {"weight_kg": 0},
        {"weight_kg": "1"},
        {"pickup_end": "2000-01-01T00:00:00Z"},  # 早於開始
        {"pickup_start": "not-a-date"},
        {"discount_price": None},
    ],
)
def test_create_listing_validation(client, shop, overrides):
    store, _ = shop
    resp = client.post(
        "/api/merchant/listings", json=_payload(**overrides), headers=auth(store.owner)
    )
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "validation_error"
    assert Listing.query.count() == 0


def test_create_listing_missing_field_and_zero_quantity(client, shop):
    store, _ = shop
    h = auth(store.owner)
    data = _payload()
    del data["weight_kg"]
    assert client.post("/api/merchant/listings", json=data, headers=h).status_code == 400
    assert client.post("/api/merchant/listings", json=[1], headers=h).status_code == 400
    assert (
        client.post("/api/merchant/listings", json=_payload(quantity=0), headers=h).status_code
        == 201
    )


def test_list_own_listings_includes_inactive_and_soldout(client, shop):
    store, other = shop
    make_listing(store, title="上架")
    make_listing(store, title="下架", is_active=False)
    make_listing(store, title="售完", quantity=0)
    make_listing(other, title="別人的")
    resp = client.get("/api/merchant/listings", headers=auth(store.owner))
    assert {x["title"] for x in resp.get_json()["items"]} == {"上架", "下架", "售完"}


def test_patch_listing_partial_and_toggle(client, shop):
    store, _ = shop
    h = auth(store.owner)
    listing = make_listing(store)
    resp = client.patch(
        f"/api/merchant/listings/{listing.id}", json={"quantity": 9, "title": "改名"}, headers=h
    )
    assert resp.status_code == 200
    assert (resp.get_json()["quantity"], resp.get_json()["title"]) == (9, "改名")
    resp = client.patch(
        f"/api/merchant/listings/{listing.id}", json={"is_active": False}, headers=h
    )
    assert resp.get_json()["is_active"] is False
    assert client.get(f"/api/listings/{listing.id}").status_code == 404
    resp = client.patch(f"/api/merchant/listings/{listing.id}", json={"is_active": True}, headers=h)
    assert resp.get_json()["is_active"] is True
    assert client.get(f"/api/listings/{listing.id}").status_code == 200


def test_patch_listing_validation_uses_merged_values(client, shop):
    store, _ = shop
    h = auth(store.owner)
    listing = make_listing(store, original_price=80, discount_price=40)
    url = f"/api/merchant/listings/{listing.id}"
    assert client.patch(url, json={"discount_price": 80}, headers=h).status_code == 400
    assert client.patch(url, json={"original_price": 30}, headers=h).status_code == 400
    assert client.patch(url, json={"quantity": -1}, headers=h).status_code == 400
    assert client.patch(url, json={"is_active": "yes"}, headers=h).status_code == 400
    assert client.patch(url, json={"title": None}, headers=h).status_code == 400
    assert (
        client.patch(url, json={"pickup_end": "2000-01-01T00:00:00Z"}, headers=h).status_code == 400
    )
    assert client.patch(url, json={"original_price": 100}, headers=h).status_code == 200


def test_cross_store_access_is_404(client, shop):
    store, other = shop
    theirs = make_listing(other, title="別人的")
    h = auth(store.owner)
    url = f"/api/merchant/listings/{theirs.id}"
    assert client.patch(url, json={"quantity": 99}, headers=h).status_code == 404
    assert client.delete(url, headers=h).status_code == 404
    assert client.patch("/api/merchant/listings/9999", json={}, headers=h).status_code == 404
    db.session.refresh(theirs)
    assert theirs.quantity == 5 and theirs.is_active is True


def test_delete_is_soft(client, shop):
    store, _ = shop
    listing = make_listing(store)
    resp = client.delete(f"/api/merchant/listings/{listing.id}", headers=auth(store.owner))
    assert resp.status_code == 204 and resp.data == b""
    db.session.expire_all()
    assert db.session.get(Listing, listing.id).is_active is False
    mine = client.get("/api/merchant/listings", headers=auth(store.owner)).get_json()["items"]
    assert [x["is_active"] for x in mine] == [False]
