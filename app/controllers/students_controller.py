from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.services import student_service as service
from app.services.student_service import StudentServiceError
from app.services.access import require_roles

students_bp=Blueprint('students',__name__,url_prefix='/students')

@students_bp.before_request
@require_roles('GIAO_VU')
def authorize(): pass

@students_bp.get('/')
def index():
    keyword=request.args.get('q','').strip()
    return render_template('students/list.html',rows=service.list_students(keyword),keyword=keyword)

@students_bp.route('/new',methods=['GET','POST'])
def create():
    if request.method=='POST':
        try:
            service.create_student(request.form); flash('Đã tiếp nhận hồ sơ, chờ phân lớp.','success'); return redirect(url_for('students.index'))
        except StudentServiceError as e: flash(str(e),'danger')
    return render_template('students/form.html',student=None,form=request.form,rules=service.get_rules(),genders=service.GENDERS,years=service.list_years(),blocks=service.list_blocks())

@students_bp.route('/<int:ma_hs>/edit',methods=['GET','POST'])
def edit(ma_hs):
    try:
        s=service.get_student_or_error(ma_hs)
        if request.method=='POST':
            service.update_student(ma_hs,request.form); flash('Đã cập nhật hồ sơ.','success'); return redirect(url_for('students.index'))
    except StudentServiceError as e:
        flash(str(e),'danger'); return redirect(url_for('students.index'))
    return render_template('students/form.html',student=s,form=request.form,rules=service.get_rules(),genders=service.GENDERS,years=service.list_years(),blocks=service.list_blocks())

@students_bp.post('/<int:ma_hs>/delete')
def delete(ma_hs):
    try: service.delete_student(ma_hs); flash('Đã xóa hồ sơ.','success')
    except StudentServiceError as e: flash(str(e),'danger')
    return redirect(url_for('students.index'))

@students_bp.route('/<int:ma_hs>/year-result',methods=['GET','POST'])
def year_result(ma_hs):
    try:
        student=service.get_student_or_error(ma_hs)
        if request.method=='POST':
            service.record_year_result(ma_hs,request.form); flash('Đã lưu kết quả năm học.','success'); return redirect(url_for('students.index'))
    except StudentServiceError as e:
        flash(str(e),'danger'); return redirect(url_for('students.index'))
    return render_template('students/year_result.html',student=student,years=service.list_years())


@students_bp.route('/<int:ma_hs>/reconcile',methods=['GET','POST'])
def reconcile(ma_hs):
    try:
        if request.method=='POST':
            if request.form.get('action')=='intake': service.reconcile_intake(ma_hs,request.form)
            elif request.form.get('action')=='placement': service.reconcile_placement(ma_hs,request.form)
            else: raise StudentServiceError('Thao tác không hợp lệ.')
            flash('Đã bổ sung dữ liệu thiếu.','success'); return redirect(url_for('students.reconcile',ma_hs=ma_hs))
        s,placements=service.legacy_student_data(ma_hs)
    except StudentServiceError as e:
        flash(str(e),'danger'); return redirect(url_for('students.index'))
    return render_template('students/reconcile.html',student=s,placements=placements,years=service.list_years(),blocks=service.list_blocks())
