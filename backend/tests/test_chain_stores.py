from datetime import datetime, timedelta, timezone

import pytest

from app.services import chain_stores as cs

TPE = timezone(timedelta(hours=8))


def at(hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(2026, 12, 18, h, m, tzinfo=TPE)


SEVEN = cs.load_data()["chains"]["seven"]
FAMILY = cs.load_data()["chains"]["family"]


@pytest.mark.parametrize(
    ("hhmm", "status", "discount", "until", "starts_at"),
    [
        ("09:59", "not_yet", "65折", None, "10:00"),
        ("10:00", "active", "65折", "17:00", None),
        ("16:59", "active", "65折", "17:00", None),
        ("17:00", "not_yet", "8折", None, "19:00"),
        ("19:30", "active", "8折", "20:00", None),
        ("20:00", "active", "65折", "03:00", None),
        ("02:59", "active", "65折", "03:00", None),
        ("03:00", "not_yet", "65折", None, "10:00"),
    ],
)
def test_seven_windows(hhmm, status, discount, until, starts_at):
    d = cs.deal_status(SEVEN, at(hhmm))
    got = (d["status"], d["discount"], d["until"], d["starts_at"])
    assert got == (status, discount, until, starts_at)
    assert d["label"] == ("折扣中" if status == "active" else "未到時間")


@pytest.mark.parametrize(
    ("hhmm", "status"),
    [
        ("00:00", "not_yet"),
        ("09:59", "not_yet"),
        ("10:00", "active"),
        ("17:00", "active"),
        ("23:59", "active"),
    ],
)
def test_family_windows(hhmm, status):
    d = cs.deal_status(FAMILY, at(hhmm))
    assert d["status"] == status
    assert d["discount"] == "7折"
    if status == "not_yet":
        assert d["starts_at"] == "10:00"
    else:
        assert d["until"] == "24:00"


def test_status_uses_taipei_time_even_for_utc_input():
    # UTC 02:30 = 台北 10:30 → 折扣中
    d = cs.deal_status(FAMILY, datetime(2026, 12, 18, 2, 30, tzinfo=timezone.utc))
    assert d["status"] == "active"


def test_list_sorted_by_distance_with_radius_and_chain_filter():
    res = cs.list_chain_stores(24.2265, 120.5806, radius_km=1.0, chain="family", now=at("12:00"))
    assert res["items"], "靜宜大學 1 公里內應有全家門市"
    assert all(i["chain"] == "family" and i["distance_km"] <= 1.0 for i in res["items"])
    dists = [i["distance_km"] for i in res["items"]]
    assert dists == sorted(dists)
    assert all(i["deal"]["status"] == "active" for i in res["items"])
    assert "OpenStreetMap" in res["attribution"]
    assert {c["key"] for c in res["chains"]} == {"seven", "family"}


def test_endpoint(client):
    r = client.get("/api/chain-stores?lat=24.2265&lng=120.5806&radius_km=3&limit=5")
    assert r.status_code == 200
    body = r.get_json()
    assert len(body["items"]) == 5
    item = body["items"][0]
    keys = {
        "id", "chain", "chain_name", "name", "address", "lat", "lng",
        "distance_km", "deal", "app", "map_url",
    }
    assert keys <= set(item)
    assert item["deal"]["status"] in ("active", "not_yet")


@pytest.mark.parametrize(
    "query",
    ["lat=24.2", "lat=abc&lng=120", "lat=24&lng=120&radius_km=0", "chain=hilife", "limit=0"],
)
def test_endpoint_validation(client, query):
    r = client.get(f"/api/chain-stores?{query}")
    assert r.status_code == 400
    assert r.get_json()["error"]["code"] == "validation_error"


def test_items_carry_official_app_link_and_map_url():
    res = cs.list_chain_stores(24.2265, 120.5806, limit=10)
    assert res["items"]
    assert res["chains"]
    expected_app = {"seven": "OPEN POINT App", "family": "全家 App"}
    for item in res["items"]:
        assert item["app"]["name"] == expected_app[item["chain"]]
        assert item["app"]["url"].startswith("https://")
        assert item["app"]["hint"] and item["app"]["path"]
        assert item["map_url"] == (
            f"https://www.google.com/maps/search/?api=1&query={item['lat']},{item['lng']}"
        )
    for c in res["chains"]:
        assert c["app"]["url"].startswith("https://")
        assert c["app"]["hint"] and c["app"]["path"]
