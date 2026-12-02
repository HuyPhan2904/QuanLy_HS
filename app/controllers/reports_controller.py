"""UC08 - bao cao tong ket mon hoc; UC17 - quan ly trang thai bang diem."""
from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from app.services import grade_service

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


def _admin_required():
    return current_user.is_authenticated and current_user.vai_tro == 'ADMIN'


@reports_bp.get('/')
@login_required
def index():
    return render_template('reports/index.html')


@reports_bp.get('/api/options')
@login_required
def options():
    from app.dao import grade_dao
    assignments = grade_dao.get_all_assignments() if _admin_required() else grade_dao.get_teacher_assignments(current_user.ma_nd)
    semesters = grade_dao.get_semesters()
    return jsonify({'assignments': [{'id': a.ma_phan_cong, 'label': f'{l.ten_lop} - {m.ten_mon}'} for a,l,m in assignments],
                    'semesters': [{'id': h.ma_hk, 'label': f'{n.ten_nam_hoc} - {h.ten_hk}'} for h,n in semesters]})


@reports_bp.get('/api/data')
@login_required
def report_data():
    from app.dao import grade_dao
    try:
        assignment_id = request.args.get('ma_phan_cong', type=int)
        semester_id = request.args.get('ma_hk', type=int)
        data = grade_service.get_gradebook_data(assignment_id, semester_id, current_user.ma_nd, admin=_admin_required())
        if not data['gradebook']: return jsonify({'success': False, 'message': 'Chưa có bảng điểm cho lựa chọn này.'}), 404
        report = grade_service.get_report(data['gradebook'].ma_bang_diem)
        return jsonify({'success': True, 'gradebook_id': data['gradebook'].ma_bang_diem,
            'class_name': data['class'].ten_lop, 'subject_name': data['subject'].ten_mon,
            'semester': data['semester'].ten_hk, 'school_year': data['school_year'].ten_nam_hoc,
            'total': report['total'], 'complete': report['complete'], 'incomplete': report['incomplete'],
            'passed': report['passed'], 'not_passed': report['not_passed'],
            'rows': [{'student_id': r['student'].ma_hs, 'student_name': r['student'].ho_ten,
                      'average': str(r['average']) if r['average'] is not None else None,
                      'complete': r['complete']} for r in report['rows']],
            'save_status': data['gradebook'].trang_thai_luu, 'lock_status': data['gradebook'].trang_thai_khoa})
    except Exception as e: return jsonify({'success': False, 'message': str(e)}), 400


@reports_bp.post('/api/lock')
@login_required
def lock_gradebook():
    if not _admin_required(): return jsonify({'success': False, 'message': 'Chỉ ADMIN được khóa/mở khóa.'}), 403
    data = request.get_json(silent=True) or {}
    try:
        row = grade_service.change_lock_status(int(data['ma_bang_diem']), current_user.ma_nd, bool(data.get('lock', True)))
        return jsonify({'success': True, 'lock_status': row.trang_thai_khoa, 'message': 'Đã cập nhật trạng thái bảng điểm.'})
    except Exception as e: return jsonify({'success': False, 'message': str(e)}), 400
