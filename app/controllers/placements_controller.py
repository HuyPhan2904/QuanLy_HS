"""Blueprint chuyen lop hoc sinh (UC05)."""

from flask import Blueprint

placements_bp = Blueprint("placements", __name__, url_prefix="/placements")
