"""Blueprint lập danh sách lớp (UC04)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.dao import student_dao as dao
from app.services import student_service as service
from app.services.student_service import StudentServiceError

allocation_bp = Blueprint("allocation", __name__, url_prefix="/allocation")


@allocation_bp.get("/")
def index():
    ma_nam_hoc = request.args.get("ma_nam_hoc", type=int)
    ma_khoi = request.args.get("ma_khoi", type=int)
    rows, waiting = [], []
    if ma_nam_hoc and ma_khoi:
        rows, _ = service.list_classes_with_size(ma_nam_hoc, ma_khoi)
        waiting = dao.unplaced_students(ma_nam_hoc)
    return render_template(
        "classes/allocation.html", years=dao.list_years(), blocks=dao.list_blocks(),
        sel_year=ma_nam_hoc, sel_block=ma_khoi, rows=rows, waiting=waiting,
    )


@allocation_bp.post("/preview")
def preview():
    ma_nam_hoc = request.form.get("ma_nam_hoc", type=int)
    ma_khoi = request.form.get("ma_khoi", type=int)
    student_ids = request.form.getlist("student_ids", type=int)
    class_ids = request.form.getlist("class_ids", type=int)
    try:
        result = service.propose_allocation(ma_nam_hoc, ma_khoi, student_ids, class_ids)
    except StudentServiceError as error:
        flash(str(error), "danger")
        return redirect(url_for("allocation.index", ma_nam_hoc=ma_nam_hoc, ma_khoi=ma_khoi))
    return render_template(
        "classes/preview.html", result=result,
        ma_nam_hoc=ma_nam_hoc, ma_khoi=ma_khoi,
    )


@allocation_bp.post("/confirm")
def confirm():
    ma_nam_hoc = request.form.get("ma_nam_hoc", type=int)
    ma_khoi = request.form.get("ma_khoi", type=int)
    try:
        count = service.confirm_allocation(ma_nam_hoc, ma_khoi, request.form.getlist("pair"))
        flash(f"Đã lưu danh sách lớp cho {count} học sinh.", "success")
    except StudentServiceError as error:
        flash(str(error), "danger")
    return redirect(url_for("allocation.index", ma_nam_hoc=ma_nam_hoc, ma_khoi=ma_khoi))