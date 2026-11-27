"""Blueprint lap danh sach lop (UC04 - use case trong tam)."""

from flask import Blueprint

allocation_bp = Blueprint("allocation", __name__, url_prefix="/allocation")
