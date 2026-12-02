"""Controller cho trang tong quan va endpoint kiem tra he thong."""

from flask import Blueprint, jsonify, render_template, redirect, url_for
from app.services.access import require_roles

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def home():
    """Trang chao mung tam thoi trong Giai doan 1."""
    return render_template("home.html")


@main_bp.get("/health")
def health_check():
    """Endpoint don gian de kiem tra Flask app da khoi dong."""
    return jsonify({"status": "ok", "application": "school-management-system"}), 200


# URL cũ chỉ chuyển hướng; không còn Blueprint hoặc nghiệp vụ trùng.
@main_bp.get('/rules')
@require_roles('ADMIN')
def rules():
    return redirect(url_for('admin.rules'))


@main_bp.get('/subjects/')
@require_roles('ADMIN')
def subjects():
    return redirect(url_for('admin.subjects'))


@main_bp.get('/users/')
@require_roles('ADMIN')
def users():
    return redirect(url_for('admin.users'))


@main_bp.get('/assignments/')
@require_roles('ADMIN')
def assignments():
    return redirect(url_for('admin.assignments'))
