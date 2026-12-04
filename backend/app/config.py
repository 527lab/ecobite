import os
import tempfile


class BaseConfig:
    # Flask-SQLAlchemy 會把相對的 sqlite 路徑放在 instance/ 下 → backend/instance/ecobite.db
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or "sqlite:///ecobite.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET = os.environ.get("JWT_SECRET")
    JWT_EXPIRES_HOURS = 24
    CORS_ORIGINS = ["http://localhost:5173"]


class DevConfig(BaseConfig):
    DEBUG = True
    # 開發預設密鑰只在 dev 模式可用
    JWT_SECRET = os.environ.get("JWT_SECRET") or "dev-secret-change-me"


class TestConfig(BaseConfig):
    TESTING = True
    JWT_SECRET = "test-secret"
    # 檔案型暫存 SQLite；conftest 會為每次測試改指向新檔案
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(
        tempfile.gettempdir(), "ecobite-test.db"
    )


class ProdConfig(BaseConfig):
    DEBUG = False


CONFIGS = {
    "development": DevConfig,
    "testing": TestConfig,
    "production": ProdConfig,
}


def get_config(name=None):
    name = name or os.environ.get("APP_ENV") or "development"
    return CONFIGS.get(name, DevConfig)
