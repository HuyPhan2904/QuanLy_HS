from io import BytesIO
from flask import Blueprint,abort,request,send_file,render_template
from flask_login import current_user
from openpyxl import Workbook
from openpyxl.styles import Font,Alignment
from app.services import grade_service as service
from app.services.grade_service import GradeServiceError
from app.services.access import require_roles

exports_bp=Blueprint('exports',__name__,url_prefix='/exports')


def _xlsx(headers,rows,title,filename):
    wb=Workbook(); ws=wb.active; ws.title='Bang diem'; ws.append([title]); ws.append([]); ws.append(headers)
    for row in rows:
        ws.append(row)
        # Du lieu nguoi dung phai la text, khong thanh cong thuc Excel.
        for c in ws[ws.max_row]:
            if isinstance(c.value,str) and c.value.startswith(('=','+','-','@')): c.data_type='s'
    for c in ws[3]: c.font=Font(bold=True); c.alignment=Alignment(horizontal='center')
    ws.freeze_panes='C4'; ws.column_dimensions['B'].width=30
    out=BytesIO(); wb.save(out);out.seek(0)
    return send_file(out,as_attachment=True,download_name=filename,mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@exports_bp.get('/')
@require_roles('GIAO_VIEN')
def annual_page():
    assignments,sems=service.list_teacher_options(current_user.ma_nd)
    classes={l.ma_lop:(l,n) for _,l,_ in assignments for h,n in sems if n.ma_nam_hoc==l.ma_nam_hoc}
    return render_template('exports/annual.html',classes=classes.values())

@exports_bp.get('/annual-average.xlsx')
@require_roles('GIAO_VIEN')
def annual():
    try:
        data=service.annual_averages(request.args.get('ma_lop',type=int),current_user.ma_nd)
        rows=[[i,r['student'].ho_ten,r['lop'],float(r['hk1']) if r['hk1'] is not None else None,float(r['hk2']) if r['hk2'] is not None else None] for i,r in enumerate(data['rows'],1)]
        return _xlsx(['STT','Họ tên','Lớp','Điểm TB HK1','Điểm TB HK2'],rows,'BẢNG ĐIỂM – Năm học '+data['year'].ten_nam_hoc,'bang_diem_nam_hoc.xlsx')
    except GradeServiceError as e: abort(400,str(e))

@exports_bp.get('/grades.xlsx')
@require_roles('ADMIN','GIAO_VIEN')
def export_grades():
    # Giu API xuat chi tiet cu; UC07 chinh la annual-average.xlsx.
    try:
        data=service.get_gradebook_data(request.args.get('ma_phan_cong',type=int),request.args.get('ma_hk',type=int),current_user.ma_nd,admin=current_user.has_role('ADMIN'))
        if not data['gradebook']: abort(404,'Chưa có bảng điểm.')
        report=service.get_report(data['gradebook'].ma_bang_diem); cols=data['columns']
        rows=[[r['student'].ma_hs,r['student'].ho_ten]+[data['scores'].get(f"{r['student'].ma_hs}:{c.ma_cot_diem}",'') for c in cols]+[float(r['average']) if r['average'] is not None else None] for r in report['rows']]
        return _xlsx(['Mã học sinh','Họ tên']+[f'{c.loai_diem} lần {c.lan_thu}' for c in cols]+['Trung bình'],rows,f"BẢNG ĐIỂM - {data['class'].ten_lop} - {data['subject'].ten_mon}",'bang_diem.xlsx')
    except GradeServiceError as e: abort(400,str(e))
