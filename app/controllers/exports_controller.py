"""UC07 - xuat bang diem ra Excel."""
from io import BytesIO
from flask import Blueprint, abort, request, send_file
from flask_login import current_user, login_required
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from app.services import grade_service
from app.services.grade_service import GradeServiceError

exports_bp = Blueprint('exports', __name__, url_prefix='/exports')


@exports_bp.get('/grades.xlsx')
@login_required
def export_grades():
    try:
        assignment_id = request.args.get('ma_phan_cong', type=int)
        semester_id = request.args.get('ma_hk', type=int)
        data = grade_service.get_gradebook_data(assignment_id, semester_id, current_user.ma_nd,
                                                admin=(current_user.vai_tro == 'ADMIN'))
        if not data['gradebook']: abort(404, 'Chưa có bảng điểm.')
        report = grade_service.get_report(data['gradebook'].ma_bang_diem)
        wb = Workbook(); ws = wb.active; ws.title = 'Bang diem'
        ws.append([f"BẢNG ĐIỂM - {data['class'].ten_lop} - {data['subject'].ten_mon}"])
        ws.append([f"{data['semester'].ten_hk} - {data['school_year'].ten_nam_hoc}"])
        headers = ['Mã học sinh', 'Họ tên'] + [f"{c.loai_diem} lần {c.lan_thu}" for c in data['columns']] + ['Trung bình']
        ws.append(headers)
        score_map = data['scores']
        for row in report['rows']:
            student = row['student']
            values = [student.ma_hs, student.ho_ten]
            for col in data['columns']:
                values.append(score_map.get(f'{student.ma_hs}:{col.ma_cot_diem}', ''))
            values.append(float(row['average']) if row['average'] is not None else '')
            ws.append(values)
        for cell in ws[3]: cell.font = Font(bold=True); cell.alignment = Alignment(horizontal='center')
        ws.freeze_panes = 'C4'; ws.column_dimensions['B'].width = 28
        for column in ws.columns:
            letter = column[0].column_letter
            if letter != 'B': ws.column_dimensions[letter].width = 16
        output = BytesIO(); wb.save(output); output.seek(0)
        return send_file(output, as_attachment=True, download_name='bang_diem.xlsx',
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    except GradeServiceError as e: abort(400, str(e))
