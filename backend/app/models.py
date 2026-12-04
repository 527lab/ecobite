"""資料表模型，依 docs/SPEC.md「資料表」。SQLite 與 PostgreSQL 皆可用。"""

import secrets
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from .constants import (
    ORDER_RESERVED,
    ROLE_CONSUMER,
    VERIFY_CODE_ALPHABET,
    VERIFY_CODE_LENGTH,
)
from .extensions import db


def utcnow():
    """UTC 現在時間（naive，資料庫一律存 UTC）。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso_z(dt):
    """datetime（naive UTC）→ ISO 8601 字串（結尾 Z）；None 維持 None。"""
    if dt is None:
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt.replace(microsecond=0).isoformat() + "Z"


def generate_verify_code():
    """產生 8 碼核銷碼（大寫英數，不含易混淆字元 0/O/1/I）；唯一性由資料庫 unique 約束保證。"""
    return "".join(secrets.choice(VERIFY_CODE_ALPHABET) for _ in range(VERIFY_CODE_LENGTH))


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_CONSUMER)
    total_co2_saved = db.Column(db.Float, nullable=False, default=0.0)
    display_name = db.Column(db.String(100), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    store = db.relationship("Store", back_populates="owner", uselist=False)
    orders = db.relationship("Order", back_populates="user")

    __table_args__ = (
        CheckConstraint("role IN ('consumer', 'merchant')", name="ck_users_role"),
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """docs/API.md 的 User 物件（不含 password_hash）。"""
        return {
            "id": self.id,
            "email": self.email,
            "role": self.role,
            "display_name": self.display_name,
            "total_co2_saved": round(self.total_co2_saved or 0.0, 2),
        }


class Store(db.Model):
    __tablename__ = "stores"

    id = db.Column(db.Integer, primary_key=True)
    # 一個商家一間店
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    lat = db.Column(db.Float, nullable=False)
    lng = db.Column(db.Float, nullable=False)
    phone = db.Column(db.String(30), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    owner = db.relationship("User", back_populates="store")
    listings = db.relationship("Listing", back_populates="store")

    def to_dict(self):
        """docs/API.md 的 Store 物件。"""
        return {
            "id": self.id,
            "name": self.name,
            "address": self.address,
            "lat": self.lat,
            "lng": self.lng,
            "phone": self.phone or "",
        }


class Listing(db.Model):
    __tablename__ = "listings"

    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey("stores.id"), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    category = db.Column(db.String(20), nullable=False)
    original_price = db.Column(db.Integer, nullable=False)
    discount_price = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    weight_kg = db.Column(db.Float, nullable=False)
    pickup_start = db.Column(db.DateTime, nullable=False)
    pickup_end = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    store = db.relationship("Store", back_populates="listings")
    orders = db.relationship("Order", back_populates="listing")

    __table_args__ = (CheckConstraint("quantity >= 0", name="ck_listings_quantity_nonneg"),)

    def to_dict(self, include_store=True, distance_km=None):
        """docs/API.md 的 Listing 物件；distance_km 有給才輸出。"""
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description or "",
            "category": self.category,
            "original_price": self.original_price,
            "discount_price": self.discount_price,
            "quantity": self.quantity,
            "weight_kg": round(self.weight_kg, 2),
            "pickup_start": iso_z(self.pickup_start),
            "pickup_end": iso_z(self.pickup_end),
            "is_active": bool(self.is_active),
        }
        if include_store:
            data["store"] = self.store.to_dict()
        if distance_km is not None:
            data["distance_km"] = round(distance_km, 2)
        return data

    def to_brief_dict(self):
        """Order 內嵌的精簡 Listing：id, title, category, store。"""
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "store": self.store.to_dict(),
        }


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listings.id"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default=ORDER_RESERVED)
    verify_code = db.Column(db.String(16), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    # 下單當下快照：之後商品改價不影響統計
    unit_price = db.Column(db.Integer, nullable=False)
    unit_original_price = db.Column(db.Integer, nullable=False)
    unit_weight_kg = db.Column(db.Float, nullable=False)

    user = db.relationship("User", back_populates="orders")
    listing = db.relationship("Listing", back_populates="orders")

    __table_args__ = (
        CheckConstraint("quantity >= 1", name="ck_orders_quantity_pos"),
        CheckConstraint(
            "status IN ('reserved', 'completed', 'cancelled')", name="ck_orders_status"
        ),
    )

    def to_dict(self, include_user=False):
        """docs/API.md 的 Order 物件；include_user 只給商家端使用。"""
        data = {
            "id": self.id,
            "status": self.status,
            "quantity": self.quantity,
            "verify_code": self.verify_code,
            "created_at": iso_z(self.created_at),
            "completed_at": iso_z(self.completed_at),
            "unit_price": self.unit_price,
            "unit_original_price": self.unit_original_price,
            "unit_weight_kg": round(self.unit_weight_kg, 2),
            "listing": self.listing.to_brief_dict(),
        }
        if include_user:
            data["user"] = {"id": self.user.id, "display_name": self.user.display_name}
        return data
