"""連鎖超商（7-ELEVEN i珍食、全家友善食光）門市與即期折扣時段。

門市位置取自 OpenStreetMap（ODbL），存在 app/data/chain_stores.json；不寫進資料庫、
不可預訂、不計入永續統計——只告訴使用者「附近這間超商現在是不是即期折扣時段」。
時段一律以 Asia/Taipei（UTC+8，無日光節約）計算。
"""

import json
import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from .listings import haversine_km

TAIPEI = timezone(timedelta(hours=8))
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "chain_stores.json"
DAY_MINUTES = 24 * 60

STATUS_ACTIVE = "active"  # 折扣中
STATUS_NOT_YET = "not_yet"  # 未到時間


@lru_cache(maxsize=1)
def load_data():
    with DATA_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def _minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _windows(chain):
    """[(start, end, discount, start_label, end_label)]，end 可能跨午夜（< start）或為 24:00。"""
    return [(_minutes(s), _minutes(e), d, s, e) for s, e, d in chain["windows"]]


def _in_window(now_min, start, end):
    if start < end:
        return start <= now_min < end
    return now_min >= start or now_min < end  # 跨午夜


def _status(status, label, discount, until=None, starts_at=None):
    return {
        "status": status,
        "label": label,
        "discount": discount,
        "until": until,
        "starts_at": starts_at,
    }


def deal_status(chain, now):
    """回傳某連鎖品牌在 now（aware datetime）時的折扣狀態。"""
    local = now.astimezone(TAIPEI)
    now_min = local.hour * 60 + local.minute
    windows = _windows(chain)
    for start, end, discount, _s, end_label in windows:
        if _in_window(now_min, start, end):
            return _status(STATUS_ACTIVE, "折扣中", discount, until=end_label)
    # 未到時間：找下一個最近開始的時段
    _s, _e, discount, start_label, _el = min(windows, key=lambda w: (w[0] - now_min) % DAY_MINUTES)
    return _status(STATUS_NOT_YET, "未到時間", discount, starts_at=start_label)


def _display_name(brand, store):
    """「全家 沙鹿英才店」；OSM 沒有分店名時改用路名：「全家（臺灣大道七段142號）」。"""
    if store["branch"]:
        return f"{brand} {store['branch']}"
    road = re.sub(r"^臺中市..區", "", store["address"])
    return f"{brand}（{road}）"


def _app(chain):
    """官方 App 導流資訊：即時品項與份數只在官方 App 裡（無公開 API）。"""
    return {
        "name": chain["app_name"],
        "hint": chain["app_hint"],
        "path": chain["app_path"],
        "url": chain["official_url"],
    }


def chain_info(key):
    chain = load_data()["chains"][key]
    return {
        "key": key,
        "name": chain["name"],
        "program": chain["program"],
        "rule": chain["rule"],
        "windows": [{"start": s, "end": e, "discount": d} for s, e, d in chain["windows"]],
        "source": chain["source"],
        "source_url": chain["source_url"],
        "app": _app(chain),
    }


def list_chain_stores(lat=None, lng=None, radius_km=None, chain=None, now=None, limit=None):
    data = load_data()
    now = now or datetime.now(timezone.utc)
    statuses = {key: deal_status(c, now) for key, c in data["chains"].items()}
    items = []
    for s in data["stores"]:
        if chain and s["chain"] != chain:
            continue
        has_coords = lat is not None and lng is not None
        dist = haversine_km(lat, lng, s["lat"], s["lng"]) if has_coords else None
        if dist is not None and radius_km is not None and dist > radius_km:
            continue
        c = data["chains"][s["chain"]]
        items.append({
            "id": s["id"],
            "chain": s["chain"],
            "chain_name": c["name"],
            "program": c["program"],
            "name": _display_name(c["name"], s),
            "address": s["address"],
            "lat": s["lat"],
            "lng": s["lng"],
            "distance_km": round(dist, 3) if dist is not None else None,
            "deal": statuses[s["chain"]],
            "app": _app(c),
            "map_url": f"https://www.google.com/maps/search/?api=1&query={s['lat']},{s['lng']}",
        })
    if lat is not None and lng is not None:
        items.sort(key=lambda i: i["distance_km"])
    if limit:
        items = items[:limit]
    return {
        "items": items,
        "chains": [chain_info(k) for k in data["chains"]],
        "now": now.astimezone(TAIPEI).strftime("%H:%M"),
        "attribution": data["attribution"],
        "fetched_at": data["fetched_at"],
        "note": (
            "門市位置取自 OpenStreetMap；折扣時段為常見時段，"
            "實際品項、份數與折扣以各門市為準，不可於本平台預訂。"
        ),
    }
