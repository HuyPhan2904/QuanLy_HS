"""Blueprint quan ly va ap dung mon hoc (UC10 - use case trong tam)."""

from flask import Blueprint

subjects_bp = Blueprint("subjects", __name__, url_prefix="/subjects")
