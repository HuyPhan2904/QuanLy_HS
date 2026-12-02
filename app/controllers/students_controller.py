"""Blueprint hồ sơ học sinh: tiếp nhận và quản lý (UC03, UC11, UC12)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.services import student_service as service
from app.services.student_service import StudentServiceError

students_bp = Blueprint("students", __name__, url_prefix="/students")


@students_bp.get("/")
def index():
    keyword = request.args.get("q", "").strip()
    return render_template(
        "students/list.html", rows=service.list_students(keyword), keyword=keyword
    )


@students_bp.route("/new", methods=["GET", "POST"])
def create():
    rules = service.get_rules()
    if request.method == "POST":
        try:
            student = service.create_student(request.form)
            flash(f"Đã tiếp nhận học sinh {student.ho_ten} (chờ phân lớp).", "success")
            return redirect(url_for("students.index"))
        except StudentServiceError as error:
            flash(str(error), "danger")
    return render_template(
        "students/form.html", student=None, form=request.form, rules=rules,
        genders=service.GENDERS,
    )


@students_bp.route("/<int:ma_hs>/edit", methods=["GET", "POST"])
def edit(ma_hs):
    try:
        student = service.get_student_or_error(ma_hs)
    except StudentServiceError as error:
        flash(str(error), "danger")
        return redirect(url_for("students.index"))

    if request.method == "POST":
        try:
            service.update_student(ma_hs, request.form)
            flash("Đã cập nhật hồ sơ học sinh.", "success")
            return redirect(url_for("students.index"))
        except StudentServiceError as error:
            flash(str(error), "danger")
    return render_template(
        "students/form.html", student=student, form=request.form,
        rules=service.get_rules(), genders=service.GENDERS,
    )


@students_bp.post("/<int:ma_hs>/delete")
def delete(ma_hs):
    try:
        service.delete_student(ma_hs)
        flash("Đã xóa hồ sơ học sinh.", "success")
    except StudentServiceError as error:
        flash(str(error), "danger")
    return redirect(url_for("students.index"))