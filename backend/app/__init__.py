from flask import Flask, jsonify
from flask_cors import CORS

from .config import get_config
from .errors import register_error_handlers
from .extensions import db
from .routes import ALL_BLUEPRINTS


def create_app(config=None):
    """應用程式工廠。config 可為 dict、Config 類別或 None（依 APP_ENV 決定）。"""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(get_config())
    if isinstance(config, dict):
        app.config.update(config)
    elif config is not None:
        app.config.from_object(config)

    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp, url_prefix="/api")
    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    from . import models  # noqa: F401  確保資料表模型被載入

    return app
