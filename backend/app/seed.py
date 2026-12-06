"""示範用 Seed Data（全部為虛構資料）。

用法：flask --app wsgi seed [--reset]
- 不加 --reset：資料庫已有使用者就略過，可重複執行。
- --reset：清空四張表後重建。
商品取餐時段以「執行 seed 的當下」為基準，確保每次 seed 後都有未過期商品。
"""

# ruff: noqa: E501  （LISTINGS 資料表每列含中文說明，較長）

import random
import secrets
from datetime import timedelta

import click

from .constants import (
    CO2E_PER_KG,
    ORDER_COMPLETED,
    ROLE_CONSUMER,
    ROLE_MERCHANT,
)
from .extensions import db
from .models import Listing, Order, Store, User, generate_verify_code, utcnow

DEMO_PASSWORD = "demo1234"

# 靜宜大學周邊（約 24.226, 120.580），所有店家都在 1.5 km 內
# (店名, 地址, lat, lng, 電話)
STORES = [
    ("晨光麵包坊", "台中市沙鹿區沙田路 100 號", 24.2262, 120.5801, "04-2600-0001"),
    ("溫馨便當屋", "台中市沙鹿區中棲路 88 號", 24.2301, 120.5762, "04-2600-0002"),
    ("青草茶飲站", "台中市沙鹿區正義路 12 號", 24.2219, 120.5845, "04-2600-0003"),
    ("甜心點心小舖", "台中市沙鹿區北勢東路 36 號", 24.2335, 120.5871, "04-2600-0004"),
    ("巷口燒餅鋪", "台中市沙鹿區光華路 52 號", 24.2188, 120.5772, "04-2600-0005"),
    ("快炒小食堂", "台中市沙鹿區福利路 21 號", 24.2247, 120.5896, "04-2600-0006"),
    ("微光咖啡館", "台中市沙鹿區臺灣大道七段 200 號", 24.2281, 120.5733, "04-2600-0007"),
    ("阿嬤古早味點心", "台中市沙鹿區鹿寮路 9 號", 24.2214, 120.5818, "04-2600-0008"),
]

# 前 3 間店各配一個可登入的示範商家；其餘店家的商家帳號不可登入（隨機密碼）
DEMO_MERCHANTS = [
    ("merchant1@example.com", "晨光店長"),
    ("merchant2@example.com", "便當店長"),
    ("merchant3@example.com", "茶飲店長"),
]
DEMO_CONSUMERS = [
    ("consumer1@example.com", "小明"),
    ("consumer2@example.com", "小華"),
    ("consumer3@example.com", "小美"),
]

# (店 index, 標題, 說明, 類別, 原價, 折扣價, 份數, 每份 kg, 取餐開始(距現在小時), 結束(小時), 上架)
LISTINGS = [
    (0, "當日鮮奶吐司", "今天現烤的鮮奶吐司，晚間打烊前折扣出清。", "bakery", 80, 40, 6, 0.40, 0, 4, True),
    (0, "奶油菠蘿麵包", "外酥內軟的菠蘿麵包，每份 2 個。", "bakery", 60, 30, 8, 0.25, 0, 4, True),
    (0, "麵包惜食盲盒", "店長隨機搭配 3~4 款當日麵包，驚喜不踩雷。", "blindbox", 200, 79, 4, 0.60, 1, 5, True),
    (1, "招牌雞腿便當", "附三樣配菜與白飯，午餐時段剩餘餐點。", "bento", 110, 65, 5, 0.55, 0, 3, True),
    (1, "素食蔬菜便當", "多種時蔬搭配糙米飯。", "bento", 100, 55, 4, 0.50, 0, 3, True),
    (1, "排骨飯", "炸排骨飯，已售完。", "bento", 105, 60, 0, 0.55, 0, 3, True),
    (2, "冬瓜檸檬茶（大杯）", "當日現煮，冰量糖量固定微糖少冰。", "drink", 50, 25, 10, 0.70, 1, 6, True),
    (2, "手搖綠茶 2 杯組", "兩杯一組，適合分享。", "drink", 80, 45, 6, 1.20, 1, 6, True),
    (3, "草莓奶油蛋糕", "單片草莓蛋糕，保存期限當日。", "snack", 90, 45, 3, 0.20, 0, 4, True),
    (3, "手工布丁 3 入", "焦糖布丁三入組。", "snack", 90, 50, 5, 0.30, 0, 5, True),
    (3, "甜點惜食盲盒", "隨機甜點 2~3 件，數量有限。", "blindbox", 180, 69, 3, 0.45, 1, 5, True),
    (4, "鹹香蔥油餅", "現做蔥油餅，每份 2 片。", "snack", 60, 30, 7, 0.35, 0, 3, True),
    (4, "全麥小餐包 6 入", "適合當早餐的全麥餐包。", "bakery", 70, 35, 5, 0.30, 0, 4, True),
    (4, "舊款芝麻貝果", "已下架的商品。", "bakery", 55, 25, 3, 0.20, 0, 3, False),
    (5, "三杯雞炒飯", "熱炒店剩餘餐點，份量十足。", "bento", 120, 70, 4, 0.60, 0, 3, True),
    (5, "炒青菜加滷蛋", "清爽組合，適合搭配飯類。", "bento", 70, 35, 6, 0.40, 0, 3, True),
    (6, "拿鐵咖啡", "中杯熱拿鐵，限當日。", "drink", 75, 40, 5, 0.35, 1, 6, True),
    (6, "手工可頌", "奶油可頌，每份 2 個。", "bakery", 90, 45, 4, 0.18, 1, 5, True),
    (7, "古早味紅豆餅 5 入", "現烤紅豆餅。", "snack", 75, 40, 6, 0.40, 0, 4, True),
    (7, "傳統糕點盲盒", "隨機搭配 3 款傳統糕點。", "blindbox", 160, 59, 3, 0.50, 1, 5, True),
]

HISTORY_DAYS = 10  # 歷史訂單分布在近 10 日（含今天）
ORDERS_PER_DAY = 4


def taipei_midnight_utc(now, days_ago=0):
    """now 往前 days_ago 日的 Asia/Taipei 00:00，換算成 naive UTC。"""
    taipei = now + timedelta(hours=8)
    midnight = taipei.replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight - timedelta(days=days_ago, hours=8)


def _clear_all():
    # 依外鍵順序刪除
    for model in (Order, Listing, Store, User):
        db.session.query(model).delete()
    db.session.commit()


def _new_user(email, role, display_name, password=None):
    user = User(email=email, role=role, display_name=display_name, total_co2_saved=0.0)
    # 非示範帳號用隨機密碼，等同不可登入
    user.set_password(password or secrets.token_urlsafe(24))
    db.session.add(user)
    return user


def _create_history(rng, now, consumers, listings):
    """近 HISTORY_DAYS 日的 completed 訂單（含 unit_* 快照），並累加消費者減碳量。"""
    codes = set()
    count = 0
    for days_ago in range(HISTORY_DAYS):
        for _ in range(ORDERS_PER_DAY):
            listing = rng.choice(listings)
            consumer = rng.choice(consumers)
            quantity = rng.randint(1, 3)
            # 完成時間落在「該 Asia/Taipei 日」內（今天則在 now 之前），
            # 這樣不論何時執行 seed，趨勢圖近 7 日每天都有資料
            day_start = taipei_midnight_utc(now, days_ago)
            day_end = min(day_start + timedelta(days=1), now)
            completed = day_start + (day_end - day_start) * rng.random()
            created = completed - timedelta(minutes=rng.randint(20, 50))
            code = generate_verify_code()
            while code in codes:
                code = generate_verify_code()
            codes.add(code)
            db.session.add(
                Order(
                    user=consumer,
                    listing=listing,
                    quantity=quantity,
                    status=ORDER_COMPLETED,
                    verify_code=code,
                    created_at=created,
                    completed_at=completed,
                    unit_price=listing.discount_price,
                    unit_original_price=listing.original_price,
                    unit_weight_kg=listing.weight_kg,
                )
            )
            consumer.total_co2_saved += quantity * listing.weight_kg * CO2E_PER_KG
            count += 1
    return count


def seed_database(reset=False, now=None):
    """建立示範資料；回傳摘要 dict。已有資料且未 --reset 時略過（skipped=True）。"""
    db.create_all()
    if reset:
        _clear_all()
    elif db.session.query(User).first() is not None:
        return {"skipped": True}

    now = now or utcnow()
    rng = random.Random(527)  # 固定亂數種子，每次 seed 的歷史訂單分布一致

    stores = []
    for i, (name, address, lat, lng, phone) in enumerate(STORES):
        if i < len(DEMO_MERCHANTS):
            email, display_name = DEMO_MERCHANTS[i]
            owner = _new_user(email, ROLE_MERCHANT, display_name, DEMO_PASSWORD)
        else:
            owner = _new_user(f"shop{i + 1}@example.com", ROLE_MERCHANT, f"{name}店長")
        stores.append(
            Store(owner=owner, name=name, address=address, lat=lat, lng=lng, phone=phone)
        )
    db.session.add_all(stores)

    consumers = [
        _new_user(email, ROLE_CONSUMER, display_name, DEMO_PASSWORD)
        for email, display_name in DEMO_CONSUMERS
    ]

    listings = []
    for idx, title, desc, cat, orig, disc, qty, kg, start_h, end_h, active in LISTINGS:
        listings.append(
            Listing(
                store=stores[idx],
                title=title,
                description=desc,
                category=cat,
                original_price=orig,
                discount_price=disc,
                quantity=qty,
                weight_kg=kg,
                pickup_start=now + timedelta(hours=start_h) - timedelta(minutes=30),
                pickup_end=now + timedelta(hours=end_h + 2),
                is_active=active,
            )
        )
    db.session.add_all(listings)

    orders = _create_history(rng, now, consumers, listings)
    db.session.commit()
    return {
        "skipped": False,
        "users": len(DEMO_MERCHANTS) + len(DEMO_CONSUMERS),
        "stores": len(stores),
        "listings": len(listings),
        "orders": orders,
    }


@click.command("seed")
@click.option("--reset", is_flag=True, help="先清空所有資料表再重建示範資料")
def seed_command(reset):
    """建立校園周邊示範資料（靜宜大學附近的虛構店家與商品）。"""
    result = seed_database(reset=reset)
    if result["skipped"]:
        click.echo("資料庫已有資料，略過 seed（加 --reset 可清空重建）。")
        return
    click.echo(
        f"Seed 完成：{result['stores']} 間店、{result['listings']} 筆商品、"
        f"{result['orders']} 筆歷史訂單。示範密碼：{DEMO_PASSWORD}"
    )
