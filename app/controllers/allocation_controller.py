from uuid import uuid4
from flask import Blueprint, flash, redirect, render_template, request, url_for, current_app, session
from flask_login import current_user
from itsdangerous import URLSafeTimedSerializer, BadData
from app.services import student_service as service
from app.services.student_service import StudentServiceError
from app.services.access import require_roles

allocation_bp=Blueprint('allocation',__name__,url_prefix='/allocation')

@allocation_bp.before_request
@require_roles('GIAO_VU')
def authorize(): pass


def serializer(): return URLSafeTimedSerializer(current_app.secret_key,salt='allocation-v2')

@allocation_bp.get('/')
def index():
    y=request.args.get('ma_nam_hoc',type=int); k=request.args.get('ma_khoi',type=int); rows=[]; waiting=[]; on=None
    if y and k:
        try:
            on=service.get_allocation_date(y); rows,_=service.list_classes_with_size(y,k,on); waiting=service.eligible_students(y,k)
        except StudentServiceError as e: flash(str(e),'danger')
    return render_template('classes/allocation.html',years=service.list_years(),blocks=service.list_blocks(),sel_year=y,sel_block=k,rows=rows,waiting=waiting,on=on)

@allocation_bp.post('/preview')
def preview():
    y=request.form.get('ma_nam_hoc',type=int); k=request.form.get('ma_khoi',type=int)
    try:
        result=service.propose_allocation(y,k,request.form.getlist('student_ids',type=int),request.form.getlist('class_ids',type=int))
        rid=str(uuid4()); session['allocation_request']=rid
        token=serializer().dumps(dict(snapshot=result['snapshot'],version=result['version'],id=rid,actor=current_user.ma_nd))
        return render_template('classes/preview.html',result=result,token=token,request_id=rid,ma_nam_hoc=y,ma_khoi=k)
    except StudentServiceError as e: flash(str(e),'danger'); return redirect(url_for('allocation.index',ma_nam_hoc=y,ma_khoi=k))

@allocation_bp.post('/confirm')
def confirm():
    try:
        data=serializer().loads(request.form.get('token',''),max_age=1800)
        if data['actor']!=current_user.ma_nd: raise StudentServiceError('Đề xuất không thuộc tài khoản hiện tại.')
        # Cho phep kiem tra lai yeu cau da luu sau mat ket noi; khong ghi lai.
        if session.get('allocation_request')!=data['id'] and not service.allocation_saved(data['id']): raise StudentServiceError('Đề xuất đã hủy hoặc được thay thế.')
        pairs=[[int(x) for x in s.split(':')] for s in request.form.getlist('pair')]
        n=service.confirm_allocation(data['snapshot'],data['version'],data['id'],current_user.ma_nd,pairs)
        flash(f'Đã lưu danh sách lớp cho {n} học sinh.','success')
        return redirect(url_for('allocation.result',ma_nam_hoc=data['snapshot']['year'],ma_khoi=data['snapshot']['grade'],on=data['snapshot']['on']))
    except (BadData,ValueError,KeyError,TypeError) as e:
        flash(str(e) if isinstance(e,StudentServiceError) else 'Đề xuất không hợp lệ hoặc hết hạn.','danger'); return redirect(url_for('allocation.index'))

@allocation_bp.post('/cancel')
def cancel():
    session.pop('allocation_request',None); flash('Đã hủy, không lưu dữ liệu.','info'); return redirect(url_for('allocation.index'))


@allocation_bp.get('/status')
def status():
    request_id = request.args.get('ma_yeu_cau', '')
    result = None
    if request_id:
        try:
            result = service.allocation_status(request_id, current_user.ma_nd)
        except StudentServiceError as error:
            flash(str(error), 'danger')
    return render_template('classes/status.html', request_id=request_id, result=result)


@allocation_bp.get('/result')
def result():
    from datetime import date
    year = request.args.get('ma_nam_hoc',type=int)
    grade = request.args.get('ma_khoi',type=int)
    raw = request.args.get('on','')
    try:
        on = date.fromisoformat(raw) if raw else None
        rows = service.allocation_result(year, grade, on)
    except (StudentServiceError, ValueError):
        flash('Không thể tải danh sách. Chỉ tải lại hoặc tra cứu biên nhận; không xác nhận lại yêu cầu đã lưu.','danger')
        return redirect(url_for('allocation.status'))
    return render_template('classes/result.html',result=rows)
