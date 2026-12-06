from datetime import timedelta

import jwt

from app.auth import ALGORITHM, create_token
from app.extensions import db
from app.models import Store, User

STORE = {
    "name": "測試麵包店",
    "address": "台中市沙鹿區沙田路 1 號",
    "lat": 24.226,
    "lng": 120.58,
    "phone": "04-0000-0000",
}


def register(client, **overrides):
    body = {"email": "a@example.com", "password": "password1", "role": "consumer"}
    body.update(overrides)
    return client.post("/api/auth/register", json=body)


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_consumer(client):
    resp = register(client, display_name="小明")
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["user"]["email"] == "a@example.com"
    assert body["user"]["role"] == "consumer"
    assert body["user"]["display_name"] == "小明"
    assert body["user"]["total_co2_saved"] == 0
    payload = jwt.decode(body["token"], "test-secret", algorithms=[ALGORITHM])
    assert int(payload["sub"]) == body["user"]["id"]
    assert payload["exp"] - payload["iat"] == 24 * 3600


def test_register_merchant_creates_store(client, app):
    resp = register(client, email="m@example.com", role="merchant", store=STORE)
    assert resp.status_code == 201
    user_id = resp.get_json()["user"]["id"]
    store = Store.query.filter_by(owner_id=user_id).one()
    assert store.name == STORE["name"]
    assert store.lat == STORE["lat"]


def test_register_duplicate_email(client):
    assert register(client).status_code == 201
    resp = register(client, email="A@Example.com")  # 不分大小寫
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "conflict"


def test_register_weak_password(client):
    resp = register(client, password="short")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "validation_error"
    assert User.query.count() == 0


def test_register_invalid_email_and_role(client):
    assert register(client, email="not-an-email").status_code == 400
    assert register(client, role="admin").status_code == 400
    assert register(client, role=None).status_code == 400


def test_register_non_json_body(client):
    resp = client.post("/api/auth/register", data="x", content_type="text/plain")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "validation_error"


def test_register_merchant_missing_store(client):
    resp = register(client, role="merchant")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "validation_error"
    assert User.query.count() == 0  # 不會留下沒有店的商家


def test_register_merchant_invalid_store(client):
    bad = dict(STORE, lat="abc")
    assert register(client, role="merchant", store=bad).status_code == 400
    assert register(client, role="merchant", store=dict(STORE, lat=100)).status_code == 400
    assert register(client, role="merchant", store={k: v for k, v in STORE.items() if k != "name"}
                    ).status_code == 400
    assert User.query.count() == 0


def test_login_success(client):
    register(client)
    resp = client.post("/api/auth/login", json={"email": "a@example.com", "password": "password1"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["token"]
    assert body["user"]["email"] == "a@example.com"


def test_login_wrong_password_and_unknown_user(client):
    register(client)
    for body in (
        {"email": "a@example.com", "password": "wrong-password"},
        {"email": "nobody@example.com", "password": "password1"},
        {"email": "a@example.com"},
        {},
    ):
        resp = client.post("/api/auth/login", json=body)
        assert resp.status_code == 401
        assert resp.get_json()["error"]["code"] == "unauthorized"


def test_me_consumer_and_merchant(client):
    token = register(client).get_json()["token"]
    resp = client.get("/api/auth/me", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.get_json()["user"]["email"] == "a@example.com"
    assert "store" not in resp.get_json()

    token = register(client, email="m@example.com", role="merchant", store=STORE).get_json()[
        "token"
    ]
    resp = client.get("/api/auth/me", headers=auth_header(token))
    body = resp.get_json()
    assert body["user"]["role"] == "merchant"
    assert body["store"]["name"] == STORE["name"]


def test_me_without_token_is_401(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "unauthorized"


def test_me_bad_tokens_are_401(client, app):
    user_token = register(client).get_json()["token"]
    forged = jwt.encode({"sub": "1", "exp": 9999999999}, "other-secret", algorithm=ALGORITHM)
    for header in (
        "garbage",
        "Bearer ",
        "Bearer not.a.jwt",
        f"Bearer {forged}",
        f"Basic {user_token}",
    ):
        resp = client.get("/api/auth/me", headers={"Authorization": header})
        assert resp.status_code == 401, header


def test_expired_token_is_401(client, app):
    register(client)
    user = User.query.filter_by(email="a@example.com").one()
    token = create_token(user, expires_in=timedelta(seconds=-1))
    resp = client.get("/api/auth/me", headers=auth_header(token))
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "unauthorized"


def test_token_for_deleted_user_is_401(client, app):
    token = register(client).get_json()["token"]
    db.session.delete(User.query.one())
    db.session.commit()
    assert client.get("/api/auth/me", headers=auth_header(token)).status_code == 401


def test_password_never_in_responses(client):
    responses = [
        register(client, password="secret-pass-123"),
        client.post(
            "/api/auth/login", json={"email": "a@example.com", "password": "secret-pass-123"}
        ),
    ]
    token = responses[0].get_json()["token"]
    responses.append(client.get("/api/auth/me", headers=auth_header(token)))
    responses.append(register(client, password="secret-pass-123"))  # 409
    for resp in responses:
        text = resp.get_data(as_text=True)
        assert "secret-pass-123" not in text
        assert "password" not in text
        assert "pbkdf2" not in text and "scrypt" not in text
    user = User.query.one()
    assert user.password_hash != "secret-pass-123"
    assert user.check_password("secret-pass-123")
