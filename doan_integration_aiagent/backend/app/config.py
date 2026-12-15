from pydantic_settings import BaseSettings
from typing import List, Optional


def _build_author():
    parts = ['\u0110\u1ed7', 'Tr\u1ecdng', 'Ho\u00e0ng']
    return ' '.join(parts)


APP_AUTHOR = _build_author()
APP_AUTHOR_SHORT = 'D.T.Ho\u00e0ng'
APP_AUTHOR_INITIALS = 'DTH'


class Settings(BaseSettings):
    # === Application ===
    APP_NAME: str = "AI Chatbot Service"
    APP_ENV: str = "development"
    DEBUG: bool = True
    # Dev-only: expose POST /api/v1/dev/pytest/run + HTML UI section (never true in production)
    ENABLE_TEST_RUNNER_UI: bool = False
    SECRET_KEY: str = "your-super-secret-key-change-this-in-production-min-32-chars"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    AUTO_SEED: bool = True

    # === Admin Seed Data ===
    ADMIN_EMAIL: str = "admin@example.com"
    ADMIN_PASSWORD: str = "ChangeThisPassword123!"

    # === Staff Account Defaults ===
    # Default password assigned to newly created staff accounts.
    # Staff should change this on first login.
    STAFF_DEFAULT_PASSWORD: str = "Staff@123!"

    # === Database ===
    DATABASE_URL: str = "postgresql+asyncpg://chatbot:chatbot_password@localhost:5432/chatbot"

    # === Security ===
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ENCRYPTION_KEY: str = ""

    # === CORS ===
    # Local dev + Cloudflare Tunnel (override via env CORS_ORIGINS as JSON if needed)
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:3200",
        "http://127.0.0.1:3200",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "https://client-chatbot.hoangg04.io.vn",
        "https://api-chatbot.hoangg04.io.vn",
        "https://model-chatbot.hoangg04.io.vn",
    ]

    # Restrict which web origins a tenant may configure as customer API sources.
    CUSTOMER_SYNC_ALLOWED_ORIGINS: List[str] = [
        "http://host.docker.internal:3100",
        "http://host.docker.internal:3200",
    ]

    # === AI Providers ===
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    AI_BASE_URL: str = ""

    # === Redis ===
    REDIS_URL: str = "redis://localhost:6379/0"

    # === Cloudinary ===
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_FOLDER: str = "chatbot-uploads"

    # === File Upload ===
    MAX_UPLOAD_SIZE: int = 10485760
    UPLOAD_DIR: str = "uploads"
    ALLOWED_EXTENSIONS: str = "pdf,docx,txt,md,html"

    # === Email ===
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_TLS: bool = True

    # === WebSocket ===
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS: int = 1000

    # === Product sync — embedding (tránh rate limit Gemini / gom request OpenAI) ===
    EMBEDDING_SYNC_CHUNK_SIZE: int = 32
    EMBEDDING_SYNC_CHUNK_PAUSE_SEC: float = 0.35
    EMBEDDING_SYNC_GEMINI_DELAY_SEC: float = 0.12
    EMBEDDING_SYNC_MAX_RETRIES: int = 6

    # === Timezone ===
    TIMEZONE: str = "Asia/Ho_Chi_Minh"

    # === External channels (Messenger / Graph API) ===
    FACEBOOK_GRAPH_API_VERSION: str = "v21.0"
    # Gộp nhiều tin liên tiếp (widget + Facebook webhook); cần Redis. 0 = tắt.
    INBOUND_MESSAGE_DEBOUNCE_SECONDS: float = 2.0

    class Config:
        env_file = "../.env"
        extra = "ignore"
        case_sensitive = True


settings = Settings()
