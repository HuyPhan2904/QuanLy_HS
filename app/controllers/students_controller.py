"""Blueprint ho so hoc sinh: tiep nhan va quan ly ho so (UC03, UC11, UC12)."""

from flask import Blueprint

students_bp = Blueprint("students", __name__, url_prefix="/students")
