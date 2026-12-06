"""RBAC decorator 測試：用臨時路由驗證，後續 issue 直接 import app.auth 使用。"""

import pytest
from flask import g, jsonify

from app.auth import login_required, role_required
from app.models import User


@pytest.fixture
def rbac_client(app):
    @app.get("/api/_any")
    @login_required
    def any_user():
        return jsonify({"id": g.current_user.id})

    @app.get("/api/_merchant")
    @role_required("merchant")
    def merchant_only():
        return jsonify({"role": g.current_user.role})

    @app.get("/api/_both")
    @role_required("consumer", "merchant")
    def both():
        return jsonify({"role": g.current_user.role})

    return app.test_client()


def _token(client, role, email):
    body = {"email": email, "password": "password1", "role": role}
    if role == "merchant":
        body["store"] = {"name": "店", "address": "地址", "lat": 24.2, "lng": 120.5}
    return client.post("/api/auth/register", json=body).get_json()["token"]


def _h(token):
    return {"Authorization": f"Bearer {token}"}


def test_no_token_401(rbac_client):
    for path in ("/api/_any", "/api/_merchant", "/api/_both"):
        resp = rbac_client.get(path)
        assert resp.status_code == 401
        assert resp.get_json()["error"]["code"] == "unauthorized"


def test_login_required_sets_current_user(rbac_client):
    token = _token(rbac_client, "consumer", "c@example.com")
    resp = rbac_client.get("/api/_any", headers=_h(token))
    assert resp.status_code == 200
    assert resp.get_json()["id"] == User.query.filter_by(email="c@example.com").one().id


def test_wrong_role_403(rbac_client):
    token = _token(rbac_client, "consumer", "c@example.com")
    resp = rbac_client.get("/api/_merchant", headers=_h(token))
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "forbidden"


def test_right_role_200(rbac_client):
    token = _token(rbac_client, "merchant", "m@example.com")
    resp = rbac_client.get("/api/_merchant", headers=_h(token))
    assert resp.status_code == 200
    assert resp.get_json() == {"role": "merchant"}


def test_multiple_roles(rbac_client):
    for role, email in (("consumer", "c@example.com"), ("merchant", "m@example.com")):
        resp = rbac_client.get("/api/_both", headers=_h(_token(rbac_client, role, email)))
        assert resp.status_code == 200


def test_role_required_needs_a_role():
    with pytest.raises(ValueError):
        role_required()
