import os

# 尝试加载 .env 文件（仅设置未定义的变量）
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
if os.path.exists(_env_path):
    with open(_env_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip()
            # setdefault 只在环境变量不存在时才设置
            if key not in os.environ:
                os.environ[key] = value


class Config:
    # ── 应用密钥 ──
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "jwt-secret-key-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = 86400  # 24 hours

    # ── 服务配置 ──
    APP_HOST = os.environ.get("APP_HOST", "127.0.0.1")
    APP_PORT = int(os.environ.get("APP_PORT", 5000))
    APP_DEBUG = os.environ.get("APP_DEBUG", "false").lower() in ("true", "1", "yes")

    # ── 数据库：优先 MySQL，未配置时 fallback 到 SQLite ──
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
    MYSQL_USER = os.environ.get("MYSQL_USER", "trading")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "trading123")
    MYSQL_DB = os.environ.get("MYSQL_DB", "trading_journal")

    if MYSQL_HOST:
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
            f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}?charset=utf8mb4"
        )
    else:
        _base_dir = os.path.abspath(os.path.dirname(__file__))
        SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(_base_dir, "trading.db")

    SQLALCHEMY_TRACK_MODIFICATIONS = False
