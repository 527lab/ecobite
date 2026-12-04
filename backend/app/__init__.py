from flask import Flask, jsonify
from flask_cors import CORS

from .config import BaseConfig, apply_env_overrides, get_config, validate_config
from .errors import register_error_handlers
from .extensions import db
from .routes import ALL_BLUEPRINTS


def create_app(config=None):
    """應用程式工廠。

    config 為 None：依 APP_ENV 選設定，並套用 DATABASE_URL／JWT_SECRET 環境變數；
    config 為 Config 類別或 dict：只用該設定（不受 APP_ENV 影響），dict 以 BaseConfig 為底。
    """
    app = Flask(__name__, instance_relative_config=True)
    if config is None:
        app.config.from_object(get_config())
        apply_env_overrides(app)
    elif isinstance(config, dict):
        app.config.from_object(BaseConfig)
        app.config.update(config)
    else:
        app.config.from_object(config)
    validate_config(app)

    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp, url_prefix="/api")
    register_error_handlers(app)

    from .seed import seed_command

    app.cli.add_command(seed_command)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    from . import models  # noqa: F401  確保資料表模型被載入

    return app
