"""UC06 – Hiển thị, xác nhận lưu bảng điểm và tra cứu biên nhận."""
from flask import Blueprint, jsonify, render_template, request, current_app
from flask_login import current_user
from sqlalchemy.exc import SQLAlchemyError
from app.services import grade_service as service
from app.services.grade_service import GradeServiceError, GradeValidationError
from app.services.access import require_roles

gradebooks_bp = Blueprint('gradebooks', __name__, url_prefix='/gradebooks')


@gradebooks_bp.before_request
@require_roles('GIAO_VIEN')
def authorize():
    pass


@gradebooks_bp.errorhandler(GradeServiceError)
@gradebooks_bp.errorhandler(GradeValidationError)
def business_error(error):
    return jsonify(success=False, message=str(error)), 400


@gradebooks_bp.errorhandler(SQLAlchemyError)
def database_error(error):
    current_app.logger.error('Gradebook DB error: %s', type(error).__name__)
    return jsonify(success=False, message='Không thể đọc hoặc lưu bảng điểm. Kiểm tra trạng thái trước khi thử lại.'), 503


def _payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise GradeServiceError('Dữ liệu yêu cầu không hợp lệ.')
    return payload


def _integer(payload, name, minimum=1):
    value = payload.get(name)
    if type(value) is not int and not (isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 10):
        raise GradeServiceError(f'{name} không hợp lệ.')
    value = int(value)
    if not minimum <= value <= 2147483647:
        raise GradeServiceError(f'{name} không hợp lệ.')
    return value


@gradebooks_bp.get('/')
@gradebooks_bp.get('/entry')
def entry_page():
    assignments, semesters = service.list_teacher_options(current_user.ma_nd)
    return render_template('gradebooks/entry.html', assignments=assignments, semesters=semesters)


@gradebooks_bp.get('/api/data')
def gradebook_data():
    data = service.get_gradebook_data(request.args.get('ma_phan_cong', type=int),
                                      request.args.get('ma_hk', type=int), current_user.ma_nd)
    book = data['gradebook']
    columns = [dict(id=c.ma_cot_diem, type=c.loai_diem, attempt=c.lan_thu, coefficient=c.he_so)
               for c in data['columns']] if book else [dict(id=-i, type=k, attempt=1, coefficient=i)
               for i,k in enumerate(('15P','1T','THI'), 1)]
    return jsonify(success=True, gradebook_id=book.ma_bang_diem if book else None,
                   version=book.phien_ban if book else 0, roster_version=data['roster_version'],
                   save_status=book.trang_thai_luu if book else 'TAM', lock_status=book.trang_thai_khoa if book else 'MO',
                   class_name=data['class'].ten_lop, subject_name=data['subject'].ten_mon,
                   semester_name=data['semester'].ten_hk, school_year=data['school_year'].ten_nam_hoc,
                   students=[dict(id=s.ma_hs, name=s.ho_ten) for s in data['students']], columns=columns,
                   scores=data['scores'], transfer_hints=data['transfer_hints'],
                   averages={k: str(v) if v is not None else None for k,v in data['averages'].items()})


@gradebooks_bp.post('/api/save')
def save():
    p = _payload()
    version = _integer(p, 'version', 0)
    roster = p.get('roster_version')
    official = p.get('official', False)
    if not isinstance(roster, str) or len(roster) != 64 or type(official) is not bool:
        raise GradeServiceError('Phiên bản danh sách hoặc trạng thái lưu không hợp lệ.')
    if not isinstance(p.get('request_id'), str) or not isinstance(p.get('reviewed_students'), list):
        raise GradeServiceError('Thiếu mã yêu cầu hoặc thông tin đối chiếu.')
    result = service.save_gradebook_layout(_integer(p, 'ma_phan_cong'), _integer(p, 'ma_hk'),
        current_user.ma_nd, version, roster, p.get('columns'), p.get('entries'), official,
        request_id=p['request_id'], reviewed_students=p['reviewed_students'])
    return jsonify(success=True, **result)


@gradebooks_bp.get('/api/save-status')
def save_status():
    result = service.save_request_status(current_user.ma_nd, request.args.get('request_id'))
    return jsonify(success=True, **result)


@gradebooks_bp.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    return response
