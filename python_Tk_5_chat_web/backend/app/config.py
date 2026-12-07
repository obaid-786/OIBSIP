import os
from datetime import timedelta

# 1. Read the database URL from the environment (Render), SQLite locally
_db_url = os.environ.get("DATABASE_URL", "sqlite:///chat.db")

# 2. Force the psycopg2 driver for any Postgres URL
if _db_url.startswith("postgres://"):
    _db_url = _db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif _db_url.startswith("postgresql://"):
    _db_url = _db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

# 3. Engine options: small pool for Supabase free tier, nothing special for SQLite
_engine_options = {"pool_pre_ping": True}
if _db_url.startswith("postgresql"):
    _engine_options.update(
        pool_size=5,
        max_overflow=5,
        pool_recycle=280,
    )


class Config:
    SECRET_KEY = os.environ.get(
        "SECRET_KEY", "dev-secret-key-change-me-in-production"
    )

    # Database
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = _engine_options

    # Frontend URL for CORS
    FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

    # Session cookie settings (Vercel <-> Render, cross-site)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "None"
    SESSION_COOKIE_SECURE = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)