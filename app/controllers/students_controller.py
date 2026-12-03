from flask import Blueprint, flash, redirect, render_template, request, url_for, session, current_app
from flask_login import current_user
from itsdangerous import URLSafeTimedSerializer, BadData
from datetime import date
from uuid import uuid4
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
    current_classes = service.current_classes_for_display()
    return render_template('students/list.html', rows=service.list_students(keyword, current_classes),
                           keyword=keyword, current_classes=current_classes)

def _intake_form(form=None):
    return render_template('students/form.html', student=None, form=form or {},
                           rules=service.get_rules(), genders=service.GENDERS,
                           years=service.list_years(), blocks=service.list_blocks())


def _intake_serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt='uc03-intake-v1')


@students_bp.route('/new', methods=['GET', 'POST'])
def create():
    if request.method == 'GET':
        return _intake_form()
    form = request.form.to_dict()
    form.pop('csrf_token', None)
    try:
        preview = service.preview_student(form)
        nonce = str(uuid4())
        session['intake_preview'] = nonce
        token = _intake_serializer().dumps({'actor':current_user.ma_nd, 'nonce':nonce,
            'day':date.today().isoformat(), 'form':form})
        return render_template('students/preview.html', preview=preview, token=token)
    except StudentServiceError as error:
        flash(str(error), 'danger')
        return _intake_form(form), 400


@students_bp.post('/new/confirm')
def confirm_intake():
    try:
        data = _intake_serializer().loads(request.form.get('token',''), max_age=900)
        if (data['actor'] != current_user.ma_nd or data['day'] != date.today().isoformat()
                or data['nonce'] != session.get('intake_preview')):
            raise StudentServiceError('Bản xem trước không còn hợp lệ.')
        service.create_student(data['form'])
        session.pop('intake_preview', None)
        flash('Đã tiếp nhận hồ sơ, chờ phân lớp.', 'success')
        return redirect(url_for('students.index'))
    except (BadData, KeyError, TypeError):
        flash('Bản xem trước không hợp lệ hoặc hết hạn.', 'danger')
        return redirect(url_for('students.create'))
    except StudentServiceError as error:
        flash(str(error), 'danger')
        return _intake_form(data.get('form') if 'data' in locals() and data['actor'] == current_user.ma_nd else None), 400


@students_bp.post('/new/cancel')
def cancel_intake():
    session.pop('intake_preview', None)
    flash('Đã hủy tiếp nhận, không lưu hồ sơ.', 'info')
    return redirect(url_for('students.index'))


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


@students_bp.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    return response
