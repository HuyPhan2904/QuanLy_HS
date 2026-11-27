"""Controller cho trang tong quan va endpoint kiem tra he thong."""

from flask import Blueprint, jsonify, render_template

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def home():
    """Trang chao mung tam thoi trong Giai doan 1."""
    return render_template("home.html")


@main_bp.get("/health")
def health_check():
    """Endpoint don gian de kiem tra Flask app da khoi dong."""
    return jsonify({"status": "ok", "application": "school-management-system"}), 200
