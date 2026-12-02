"""Blueprint quản lý quy định (UC09)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.services import student_service as service
from app.services.student_service import StudentServiceError

academics_bp = Blueprint("academics", __name__)


@academics_bp.route("/rules", methods=["GET", "POST"])
def rules():
    if request.method == "POST":
        try:
            service.update_rules(request.form)
            flash("Đã cập nhật quy định.", "success")
            return redirect(url_for("academics.rules"))
        except StudentServiceError as error:
            flash(str(error), "danger")
    return render_template(
        "classes/rules.html", rules=service.get_rules(), labels=service.RULE_LABELS,
    )