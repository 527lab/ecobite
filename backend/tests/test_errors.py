from app.errors import ApiError


def test_404_uses_error_format(client):
    resp = client.get("/api/nope")
    assert resp.status_code == 404
    body = resp.get_json()
    assert body["error"]["code"] == "not_found"
    assert body["error"]["message"]


def test_405_uses_error_format(client):
    resp = client.post("/api/health")
    assert resp.status_code == 405
    assert resp.get_json()["error"]["code"] == "method_not_allowed"


def test_api_error(app, client):
    @app.get("/api/_boom")
    def boom():
        raise ApiError(409, "sold_out", "已售完")

    resp = client.get("/api/_boom")
    assert resp.status_code == 409
    assert resp.get_json() == {"error": {"code": "sold_out", "message": "已售完"}}


def test_500_uses_error_format(app, client):
    @app.get("/api/_crash")
    def crash():
        raise RuntimeError("x")

    resp = client.get("/api/_crash")
    assert resp.status_code == 500
    assert resp.get_json()["error"]["code"] == "internal_error"
