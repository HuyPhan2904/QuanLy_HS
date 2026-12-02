"""UC08: báo cáo tổng kết môn học; UC17: khóa/mở khóa bảng điểm."""
from flask import Blueprint, jsonify, render_template, request, abort
from flask_login import current_user, login_required
from app.services import grade_service

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


def _require_admin():
    if not current_user.is_authenticated or current_user.vai_tro != 'ADMIN':
        abort(403)


@reports_bp.get('/')
@login_required
def index():
    _require_admin()
    return render_template('reports/index.html')


@reports_bp.get('/api/options')
@login_required
def report_options():
    _require_admin()
    data = grade_service.get_report_options()
    return jsonify({
        'years': [{'id': x.ma_nam_hoc, 'name': x.ten_nam_hoc} for x in data['years']],
        'subjects': [{'id': x.ma_mon, 'name': x.ten_mon} for x in data['subjects']],
    })


@reports_bp.get('/api/semesters')
@login_required
def report_semesters():
    _require_admin()
    year_id = request.args.get('ma_nam_hoc', type=int)
    if not year_id:
        return jsonify({'success': False, 'message': 'Vui lòng chọn năm học.'}), 400
    rows = grade_service.get_report_semesters(year_id)
    return jsonify({'semesters': [{'id': x.ma_hk, 'name': x.ten_hk} for x in rows]})


@reports_bp.get('/api/data')
@login_required
def report_data():
    _require_admin()
    try:
        data = grade_service.get_class_report(
            request.args.get('ma_nam_hoc', type=int),
            request.args.get('ma_hk', type=int),
            request.args.get('ma_mon', type=int),
        )
        return jsonify({
            'success': True,
            'report_date': data['report_date'].isoformat(),
            'total_classes': data['total_classes'],
            'rows': [{
                'class_id': row['class_id'],
                'class_name': row['class_name'],
                'headcount': row['headcount'],
                'achieved': row['achieved'],
                'missing': row['missing'],
                'rate': str(row['rate']) if row['rate'] is not None else None,
                'notes': row['notes'],
                'status': row['status'],
                'gradebook_id': row['gradebook_id'],
                'save_status': row['save_status'],
                'lock_status': row['lock_status'],
            } for row in data['rows']],
        })
    except Exception as error:
        return jsonify({'success': False, 'message': str(error)}), 400


@reports_bp.post('/api/lock')
@login_required
def lock_gradebook():
    _require_admin()
    payload = request.get_json(silent=True) or {}
    try:
        gradebook_id = int(payload.get('ma_bang_diem'))
        lock = payload.get('lock')
        if not isinstance(lock, bool):
            raise ValueError('Trạng thái khóa/mở khóa không hợp lệ.')
        row = grade_service.change_lock_status(gradebook_id, current_user.ma_nd, lock)
        return jsonify({
            'success': True,
            'lock_status': row.trang_thai_khoa,
            'actor_id': row.ma_nd_cap_nhat_trang_thai,
            'changed_at': row.thoi_diem_cap_nhat_trang_thai.isoformat(sep=' ', timespec='seconds'),
            'message': 'Đã khóa bảng điểm.' if lock else 'Đã mở khóa bảng điểm.',
        })
    except Exception as error:
        return jsonify({'success': False, 'message': str(error)}), 400
