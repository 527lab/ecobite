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
    # 連線池取用前先 ping，避免 Render／Supabase 回收閒置連線後首筆請求出錯
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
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


def normalize_database_url(url):
    """整理平台給的 PostgreSQL 連線字串。

    - postgres:// → postgresql://（SQLAlchemy 2.x 不認 postgres://）
    - 沒指定驅動的 postgresql:// 明確補成 postgresql+psycopg2://：
      SQLAlchemy 2.1 起預設驅動改為 psycopg v3，會與 requirements.txt 的 psycopg2-binary 不符。
    """
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


def parse_cors_origins(value):
    """以逗號分隔的字串轉成來源清單，忽略空白與空項目，並去掉結尾斜線（Origin header 不含斜線）。"""
    items = (item.strip().rstrip("/") for item in value.split(","))
    return [item for item in items if item]


def apply_env_overrides(app):
    """在 create_app() 執行時（而非 import 時）讀取環境變數。"""
    database_url = (os.environ.get("DATABASE_URL") or "").strip()
    if database_url:
        app.config["SQLALCHEMY_DATABASE_URI"] = normalize_database_url(database_url)
    jwt_secret = os.environ.get("JWT_SECRET")
    if jwt_secret:
        app.config["JWT_SECRET"] = jwt_secret
    cors_origins = parse_cors_origins(os.environ.get("CORS_ORIGINS") or "")
    if cors_origins:
        app.config["CORS_ORIGINS"] = cors_origins


def validate_config(app):
    """非 debug／testing 時，JWT_SECRET 必須設定且不得為佔位值。"""
    if app.config.get("DEBUG") or app.config.get("TESTING"):
        return
    secret = (app.config.get("JWT_SECRET") or "").strip()
    if secret in INSECURE_SECRETS:
        raise RuntimeError("正式環境必須以環境變數 JWT_SECRET 設定安全的密鑰")
