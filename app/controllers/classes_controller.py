from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.services import student_service as service
from app.services.student_service import StudentServiceError
from app.services.access import require_roles

classes_bp=Blueprint('classes',__name__,url_prefix='/classes')

@classes_bp.before_request
@require_roles('GIAO_VU')
def authorize(): pass

@classes_bp.get('/')
def index():
    y=request.args.get('ma_nam_hoc',type=int); k=request.args.get('ma_khoi',type=int)
    rows,rules=service.list_classes_with_size(y,k)
    return render_template('classes/list.html',rows=rows,rules=rules,years=service.list_years(),blocks=service.list_blocks(),sel_year=y,sel_block=k)

@classes_bp.route('/new',methods=['GET','POST'])
def create():
    if request.method=='POST':
        try: service.create_class(request.form); flash('Đã tạo lớp.','success'); return redirect(url_for('classes.index'))
        except StudentServiceError as e: flash(str(e),'danger')
    return render_template('classes/form.html',lop=None,form=request.form,years=service.list_years(),blocks=service.list_blocks())

@classes_bp.route('/<int:ma_lop>/edit',methods=['GET','POST'])
def edit(ma_lop):
    try:
        lop=service.get_class_or_error(ma_lop)
        if request.method=='POST': service.rename_class(ma_lop,request.form); flash('Đã đổi tên.','success'); return redirect(url_for('classes.index'))
    except StudentServiceError as e: flash(str(e),'danger'); return redirect(url_for('classes.index'))
    return render_template('classes/form.html',lop=lop,form=request.form,years=service.list_years(),blocks=service.list_blocks())

@classes_bp.get('/<int:ma_lop>')
def detail(ma_lop):
    try: lop,students,capacity=service.get_class_detail(ma_lop)
    except StudentServiceError as e: flash(str(e),'danger'); return redirect(url_for('classes.index'))
    return render_template('classes/detail.html',lop=lop,students=students,capacity=capacity)

@classes_bp.post('/<int:ma_lop>/delete')
def delete(ma_lop):
    try: service.delete_class(ma_lop); flash('Đã xóa lớp.','success')
    except StudentServiceError as e: flash(str(e),'danger')
    return redirect(url_for('classes.index'))
