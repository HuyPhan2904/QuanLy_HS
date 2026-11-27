"""Blueprint bao cao tong ket mon hoc (UC08 - use case trong tam)."""

from flask import Blueprint

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")
