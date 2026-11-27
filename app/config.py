"""Cau hinh tap trung cua ung dung."""

import os

from dotenv import load_dotenv

# Nap .env truoc khi doc cac bien moi truong.
load_dotenv()


class Config:
    # Khong su dung secret key mac dinh khi trien khai that.
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-only-change-this-secret-key")

    # Duong dan sqlite:///school.db duoc Flask-SQLAlchemy dat trong instance/.
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///school.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {
            "check_same_thread": False,
            "timeout": 20,
        }
    }

    # Bao mat session va form.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"
    WTF_CSRF_ENABLED = True

    # Cau hinh chay local.
    HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    PORT = int(os.getenv("FLASK_PORT", "5000"))
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    # Flask-Login se duoc gan user_loader o giai doan xay dung User Model.
    LOGIN_VIEW = "auth.login"
    LOGIN_MESSAGE = "Vui lòng đăng nhập để tiếp tục."
    LOGIN_MESSAGE_CATEGORY = "warning"
