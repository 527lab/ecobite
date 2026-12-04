"""測試用假資料工廠（全部為虛構資料）。"""

from datetime import timedelta

from app.auth import create_token
from app.extensions import db
from app.models import Listing, Store, User, utcnow


def make_user(email, role="consumer", name="測試者"):
    user = User(email=email, role=role, display_name=name)
    user.set_password("password1")
    db.session.add(user)
    db.session.commit()
    return user


def make_store(email="m@example.com", name="測試麵包坊", lat=24.226, lng=120.580):
    owner = make_user(email, role="merchant", name=name + "店長")
    store = Store(owner_id=owner.id, name=name, address="台中市沙鹿區測試路 1 號", lat=lat, lng=lng)
    db.session.add(store)
    db.session.commit()
    return store


def make_listing(store, **overrides):
    now = utcnow()
    values = {
        "title": "測試吐司",
        "description": "",
        "category": "bakery",
        "original_price": 80,
        "discount_price": 40,
        "quantity": 5,
        "weight_kg": 0.4,
        "pickup_start": now - timedelta(hours=1),
        "pickup_end": now + timedelta(hours=2),
        "is_active": True,
    }
    values.update(overrides)
    listing = Listing(store_id=store.id, **values)
    db.session.add(listing)
    db.session.commit()
    return listing


def auth(user):
    """Authorization header（需在 app context 內呼叫）。"""
    return {"Authorization": f"Bearer {create_token(user)}"}
