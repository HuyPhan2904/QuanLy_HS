"""Blueprint quan ly tai khoan va vai tro (UC14, UC15)."""

from flask import Blueprint

users_bp = Blueprint("users", __name__, url_prefix="/users")
