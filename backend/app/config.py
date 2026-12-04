import os
import tempfile

# 不得用於正式環境的密鑰佔位值
INSECURE_SECRETS = {"", "change-me", "dev-secret-change-me"}


class BaseConfig:
    DEBUG = False
    TESTING = False
    # Flask-SQLAlchemy 會把相對的 sqlite 路徑放在 instance/ 下 → backend/instance/ecobite.db
    SQLALCHEMY_DATABASE_URI = "sqlite:///ecobite.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET = None
    JWT_EXPIRES_HOURS = 24
    CORS_ORIGINS = ["http://localhost:5173"]


class DevConfig(BaseConfig):
    DEBUG = True
    # 開發預設密鑰只在 dev 模式可用
    JWT_SECRET = "dev-secret-change-me"


class TestConfig(BaseConfig):
    TESTING = True
    JWT_SECRET = "test-secret"
    # 檔案型暫存 SQLite；conftest 會為每次測試改指向新檔案
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(
        tempfile.gettempdir(), "ecobite-test.db"
    )


class ProdConfig(BaseConfig):
    pass


CONFIGS = {
    "development": DevConfig,
    "testing": TestConfig,
    "production": ProdConfig,
}


def get_config(name=None):
    """依 APP_ENV 取得設定類別；未知值直接報錯（fail-closed），不退回 DevConfig。"""
    name = (name or os.environ.get("APP_ENV") or "development").strip().lower()
    if name not in CONFIGS:
        raise ValueError(f"未知的 APP_ENV：{name!r}，可用值：{', '.join(CONFIGS)}")
    return CONFIGS[name]


def apply_env_overrides(app):
    """在 create_app() 執行時（而非 import 時）讀取環境變數。"""
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    jwt_secret = os.environ.get("JWT_SECRET")
    if jwt_secret:
        app.config["JWT_SECRET"] = jwt_secret


def validate_config(app):
    """非 debug／testing 時，JWT_SECRET 必須設定且不得為佔位值。"""
    if app.config.get("DEBUG") or app.config.get("TESTING"):
        return
    secret = (app.config.get("JWT_SECRET") or "").strip()
    if secret in INSECURE_SECRETS:
        raise RuntimeError("正式環境必須以環境變數 JWT_SECRET 設定安全的密鑰")
