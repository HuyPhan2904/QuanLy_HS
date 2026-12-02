"""Controller UC06 - nhap va sua diem."""
from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from app.services import grade_service
from app.services.grade_service import GradeServiceError

gradebooks_bp = Blueprint('gradebooks', __name__, url_prefix='/gradebooks')


def _error(message, status=400): return jsonify({'success': False, 'message': str(message)}), status


@gradebooks_bp.get('/')
@gradebooks_bp.get('/entry')
@login_required
def entry_page():
    assignments, semesters = grade_service.list_teacher_options(current_user.ma_nd)
    return render_template('gradebooks/entry.html', assignments=assignments, semesters=semesters)


@gradebooks_bp.get('/api/data')
@login_required
def gradebook_data():
    try:
        data = grade_service.get_gradebook_data(request.args.get('ma_phan_cong', type=int), request.args.get('ma_hk', type=int), current_user.ma_nd)
        return jsonify({'success': True, 'gradebook_id': data['gradebook'].ma_bang_diem if data['gradebook'] else None,
            'save_status': data['gradebook'].trang_thai_luu if data['gradebook'] else 'TAM',
            'lock_status': data['gradebook'].trang_thai_khoa if data['gradebook'] else 'MO',
            'class_name': data['class'].ten_lop, 'subject_name': data['subject'].ten_mon,
            'semester_name': data['semester'].ten_hk, 'school_year': data['school_year'].ten_nam_hoc,
            'students': [{'id': s.ma_hs, 'name': s.ho_ten} for s in data['students']],
            'columns': [{'id': c.ma_cot_diem, 'type': c.loai_diem, 'attempt': c.lan_thu, 'coefficient': c.he_so} for c in data['columns']],
            'scores': data['scores']})
    except Exception as e: return _error(e)


@gradebooks_bp.post('/api/columns')
@login_required
def create_column():
    data = request.get_json(silent=True) or {}
    try:
        grade_id = grade_service.add_column(int(data['ma_phan_cong']), int(data['ma_hk']), current_user.ma_nd, data['loai_diem'])
        return jsonify({'success': True, 'gradebook_id': grade_id, 'message': 'Đã thêm cột điểm.'})
    except Exception as e: return _error(e)


@gradebooks_bp.post('/api/save')
@login_required
def save():
    data = request.get_json(silent=True) or {}
    try:
        result = grade_service.save_scores(int(data['ma_bang_diem']), current_user.ma_nd, data.get('entries', []), official=bool(data.get('official')))
        return jsonify({'success': True, **result})
    except Exception as e: return _error(e)
