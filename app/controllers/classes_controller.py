"""Blueprint quản lý lớp học (UC13)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.dao import student_dao as dao
from app.services import student_service as service
from app.services.student_service import StudentServiceError

classes_bp = Blueprint("classes", __name__, url_prefix="/classes")


@classes_bp.get("/")
def index():
    ma_nam_hoc = request.args.get("ma_nam_hoc", type=int)
    ma_khoi = request.args.get("ma_khoi", type=int)
    rows, rules = service.list_classes_with_size(ma_nam_hoc, ma_khoi)
    return render_template(
        "classes/list.html", rows=rows, rules=rules,
        years=dao.list_years(), blocks=dao.list_blocks(),
        sel_year=ma_nam_hoc, sel_block=ma_khoi,
    )


@classes_bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        try:
            lop = service.create_class(request.form)
            flash(f"Đã tạo lớp {lop.ten_lop}.", "success")
            return redirect(url_for("classes.index"))
        except StudentServiceError as error:
            flash(str(error), "danger")
    return render_template(
        "classes/form.html", lop=None, form=request.form,
        years=dao.list_years(), blocks=dao.list_blocks(),
    )


@classes_bp.route("/<int:ma_lop>/edit", methods=["GET", "POST"])
def edit(ma_lop):
    try:
        lop = service.get_class_or_error(ma_lop)
    except StudentServiceError as error:
        flash(str(error), "danger")
        return redirect(url_for("classes.index"))
    if request.method == "POST":
        try:
            service.rename_class(ma_lop, request.form)
            flash("Đã đổi tên lớp.", "success")
            return redirect(url_for("classes.index"))
        except StudentServiceError as error:
            flash(str(error), "danger")
    return render_template(
        "classes/form.html", lop=lop, form=request.form,
        years=dao.list_years(), blocks=dao.list_blocks(),
    )


@classes_bp.get("/<int:ma_lop>")
def detail(ma_lop):
    try:
        lop, students, capacity = service.get_class_detail(ma_lop)
    except StudentServiceError as error:
        flash(str(error), "danger")
        return redirect(url_for("classes.index"))
    return render_template(
        "classes/detail.html", lop=lop, students=students, capacity=capacity
    )


@classes_bp.post("/<int:ma_lop>/delete")
def delete(ma_lop):
    try:
        service.delete_class(ma_lop)
        flash("Đã xóa lớp.", "success")
    except StudentServiceError as error:
        flash(str(error), "danger")
    return redirect(url_for("classes.index"))