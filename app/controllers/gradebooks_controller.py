from flask import Blueprint,jsonify,render_template,request,current_app
from flask_login import current_user
from app.services import grade_service as service
from app.services.grade_service import GradeServiceError,GradeValidationError
from app.services.access import require_roles
from sqlalchemy.exc import SQLAlchemyError

gradebooks_bp=Blueprint('gradebooks',__name__,url_prefix='/gradebooks')

@gradebooks_bp.before_request
@require_roles('GIAO_VIEN')
def authorize(): pass

@gradebooks_bp.errorhandler(GradeServiceError)
@gradebooks_bp.errorhandler(GradeValidationError)
def business_error(e): return jsonify(success=False,message=str(e)),400

@gradebooks_bp.errorhandler(SQLAlchemyError)
def database_error(e):
    current_app.logger.error('Gradebook DB error: %s',type(e).__name__)
    return jsonify(success=False,message='Không thể đọc hoặc lưu bảng điểm. Kiểm tra trạng thái trước khi thử lại.'),503


def _payload():
    p=request.get_json(silent=True)
    if not isinstance(p,dict): raise GradeServiceError('Dữ liệu yêu cầu không hợp lệ.')
    return p


def _integer(p,name,minimum=1):
    v=p.get(name)
    if type(v) is not int and not (isinstance(v,str) and v.isascii() and v.isdigit()): raise GradeServiceError(f'{name} không hợp lệ.')
    v=int(v)
    if v<minimum or v>2147483647: raise GradeServiceError(f'{name} không hợp lệ.')
    return v

@gradebooks_bp.get('/')
@gradebooks_bp.get('/entry')
def entry_page():
    assignments,sems=service.list_teacher_options(current_user.ma_nd)
    return render_template('gradebooks/entry.html',assignments=assignments,semesters=sems)

@gradebooks_bp.get('/api/data')
def gradebook_data():
    data=service.get_gradebook_data(request.args.get('ma_phan_cong',type=int),request.args.get('ma_hk',type=int),current_user.ma_nd)
    book=data['gradebook']; cols=data['columns']
    return jsonify(success=True,gradebook_id=book.ma_bang_diem if book else None,version=book.phien_ban if book else 0,roster_version=data['roster_version'],save_status=book.trang_thai_luu if book else 'TAM',lock_status=book.trang_thai_khoa if book else 'MO',class_name=data['class'].ten_lop,subject_name=data['subject'].ten_mon,semester_name=data['semester'].ten_hk,school_year=data['school_year'].ten_nam_hoc,students=[dict(id=s.ma_hs,name=s.ho_ten) for s in data['students']],columns=[dict(id=c.ma_cot_diem,type=c.loai_diem,attempt=c.lan_thu,coefficient=c.he_so) for c in cols] if book else [dict(id=-1,type='15P',attempt=1,coefficient=1),dict(id=-2,type='1T',attempt=1,coefficient=2),dict(id=-3,type='THI',attempt=1,coefficient=3)],scores=data['scores'],transfer_hints=data['transfer_hints'])

@gradebooks_bp.post('/api/columns')
def create_column():
    p=_payload(); gid=service.add_column(_integer(p,'ma_phan_cong'),_integer(p,'ma_hk'),current_user.ma_nd,p.get('loai_diem'),_integer(p,'version'))
    return jsonify(success=True,gradebook_id=gid,message='Đã thêm cột.')

@gradebooks_bp.post('/api/columns/remove')
def remove_column():
    p=_payload(); service.remove_column(_integer(p,'ma_bang_diem'),current_user.ma_nd,_integer(p,'ma_cot_diem'),_integer(p,'version')); return jsonify(success=True,message='Đã xóa cột chưa có điểm.')

@gradebooks_bp.post('/api/save')
def save():
    p=_payload(); version=_integer(p,'version',0); roster=p.get('roster_version'); official=p.get('official',False)
    if not isinstance(roster,str) or len(roster)!=64 or type(official) is not bool: raise GradeServiceError('Phiên bản danh sách hoặc trạng thái lưu không hợp lệ.')
    if 'columns' in p:
        result=service.save_gradebook_layout(_integer(p,'ma_phan_cong'),_integer(p,'ma_hk'),current_user.ma_nd,version,roster,p['columns'],p.get('entries'),official)
    elif version==0:
        result=service.save_new_gradebook(_integer(p,'ma_phan_cong'),_integer(p,'ma_hk'),current_user.ma_nd,p.get('entries'),official,roster)
    else:
        result=service.save_scores(_integer(p,'ma_bang_diem'),current_user.ma_nd,p.get('entries'),official,version,roster)
    return jsonify(success=True,**result)
