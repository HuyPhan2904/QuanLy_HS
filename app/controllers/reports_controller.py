from flask import Blueprint,jsonify,render_template,request,current_app
from flask_login import current_user
from sqlalchemy.exc import SQLAlchemyError
from app.services import grade_service as service
from app.services.grade_service import GradeServiceError
from app.services.access import require_roles

reports_bp=Blueprint('reports',__name__,url_prefix='/reports')

@reports_bp.before_request
@require_roles('ADMIN')
def authorize(): pass

@reports_bp.errorhandler(GradeServiceError)
def business_error(e): return jsonify(success=False,message=str(e)),400

@reports_bp.errorhandler(SQLAlchemyError)
def database_error(e):
    current_app.logger.error('Report DB error: %s',type(e).__name__)
    return jsonify(success=False,message='Không thể lấy hoặc lưu dữ liệu báo cáo.'),503

@reports_bp.get('/')
def index(): return render_template('reports/index.html')

@reports_bp.get('/api/options')
def report_options():
    data=service.get_report_options();return jsonify(years=[dict(id=y.ma_nam_hoc,name=y.ten_nam_hoc) for y in data['years']],subjects=[dict(id=m.ma_mon,name=m.ten_mon) for m in data['subjects']])

@reports_bp.get('/api/semesters')
def report_semesters():
    y=request.args.get('ma_nam_hoc',type=int)
    if not y: raise GradeServiceError('Vui lòng chọn năm học.')
    return jsonify(semesters=[dict(id=h.ma_hk,name=h.ten_hk) for h in service.get_report_semesters(y)])

@reports_bp.get('/api/data')
def report_data():
    data=service.get_class_report(request.args.get('ma_nam_hoc',type=int),request.args.get('ma_hk',type=int),request.args.get('ma_mon',type=int))
    return jsonify(success=True,report_date=data['report_date'].isoformat(),total_classes=data['total_classes'],rows=[dict(r,rate=str(r['rate']) if r['rate'] is not None else None) for r in data['rows']])

@reports_bp.post('/api/lock')
def lock_gradebook():
    p=request.get_json(silent=True)
    if not isinstance(p,dict) or type(p.get('lock')) is not bool or type(p.get('ma_bang_diem')) is not int or p['ma_bang_diem']<=0: raise GradeServiceError('Yêu cầu khóa/mở khóa không hợp lệ.')
    row=service.change_lock_status(p['ma_bang_diem'],current_user.ma_nd,p['lock'])
    return jsonify(success=True,lock_status=row.trang_thai_khoa,actor_id=row.ma_nd_cap_nhat_trang_thai,changed_at=row.thoi_diem_cap_nhat_trang_thai.isoformat(sep=' ',timespec='seconds'),message='Đã cập nhật trạng thái bảng điểm.')
