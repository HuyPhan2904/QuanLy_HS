"""Blueprint bang diem va nhap diem (UC06 trong tam, UC17 theo README)."""

from flask import Blueprint

gradebooks_bp = Blueprint("gradebooks", __name__, url_prefix="/gradebooks")
