"""Blueprint chuyển lớp học sinh (UC05)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.dao import student_dao as dao
from app.services import student_service as service
from app.services.student_service import StudentServiceError

placements_bp = Blueprint("placements", __name__, url_prefix="/placements")


@placements_bp.route("/move", methods=["GET", "POST"])
def move():
    if request.method == "POST":
        try:
            student, lop_cu, lop_moi = service.move_student(
                request.form.get("ma_hs", type=int),
                request.form.get("ma_lop_moi", type=int),
            )
            flash(f"Đã chuyển {student.ho_ten}: {lop_cu.ten_lop} → {lop_moi.ten_lop}.", "success")
            return redirect(url_for("placements.move"))
        except StudentServiceError as error:
            flash(str(error), "danger")
    years = {y.ma_nam_hoc: y.ten_nam_hoc for y in dao.list_years()}
    return render_template(
        "classes/move.html",
        students=dao.search_students(), classes=dao.list_classes(), years=years,
    )