import os
from datetime import timedelta
from sqlalchemy.pool import NullPool

# 1. Fetch the Database URL from the environment (Render)
_db_url = os.environ.get("DATABASE_URL", "sqlite:///chat.db")

# 2. Force psycopg2 driver if Supabase provides a standard postgres URL
if _db_url.startswith("postgres://"):
    _db_url = _db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif _db_url.startswith("postgresql://"):
    _db_url = _db_url.replace("postgresql://", "postgresql+psycopg2://", 1)


class Config:
    SECRET_KEY = os.environ.get(
        "SECRET_KEY", "dev-secret-key-change-me-in-production"
    )

    # Database Settings
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Engine options for Supabase free tier
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "poolclass": NullPool, # Prevents connection exhaustion on Supabase
    }

    # Frontend URL for CORS
    FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

    # Session Cookie Settings (Crucial for Vercel <-> Render)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "None"  # Allows cross-site cookies
    SESSION_COOKIE_SECURE = True      # Required when SameSite is None
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)