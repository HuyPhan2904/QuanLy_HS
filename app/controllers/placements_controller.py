from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.services import student_service as service
from app.services.student_service import StudentServiceError
from app.services.access import require_roles

placements_bp=Blueprint('placements',__name__,url_prefix='/placements')

@placements_bp.route('/move',methods=['GET','POST'])
@require_roles('GIAO_VU')
def move():
    if request.method=='POST':
        try:
            s,old,new=service.move_student(request.form.get('ma_hs',type=int),request.form.get('ma_lop_moi',type=int))
            flash(f'Đã chuyển {s.ho_ten}: {old.ten_lop} → {new.ten_lop}.','success'); return redirect(url_for('placements.move'))
        except StudentServiceError as e: flash(str(e),'danger')
    try:
        options = service.move_options()
    except StudentServiceError as e:
        flash(str(e), 'danger')
        options = dict(years=[], blocks=[], classes=[], students=[])
    return render_template('classes/move.html', options=options,
                           selected=request.form)
