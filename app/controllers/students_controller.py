"""Blueprint ho so hoc sinh: tiep nhan va quan ly ho so (UC03, UC11, UC12)."""

from flask import Blueprint

students_bp = Blueprint("students", __name__, url_prefix="/students")
from flask import Blueprint,flash,redirect,render_template,request,url_for
from app.dao.student_dao import StudentDAO
from app.services.student_service import StudentService
students_bp=Blueprint('students',__name__,url_prefix='/students')
@students_bp.get('/')
def index():return render_template('students/index.html',students=StudentDAO.list(request.args.get('q'),request.args.get('status')))
@students_bp.route('/new',methods=['GET','POST'])
def create():
 if request.method=='POST':
  try:
   s=StudentService.receive(request.form);flash('Da tiep nhan ho so #%s.'%s.ma_hs,'success');return redirect(url_for('students.detail',ma_hs=s.ma_hs))
  except (ValueError,TypeError) as e:flash(str(e),'danger')
 return render_template('students/form.html')
@students_bp.get('/<int:ma_hs>')
def detail(ma_hs):
 s=StudentDAO.get_by_id(ma_hs)
 if not s:flash('Khong tim thay hoc sinh.','warning');return redirect(url_for('students.index'))
 return render_template('students/detail.html',student=s)
@students_bp.post('/<int:ma_hs>/update')
def update(ma_hs):
 from app.extensions import db
 s=StudentDAO.get_by_id(ma_hs)
 if not s:return redirect(url_for('students.index'))
 s.ho_ten=request.form.get('ho_ten',s.ho_ten).strip();s.dia_chi=request.form.get('dia_chi',s.dia_chi).strip();s.so_dien_thoai=request.form.get('so_dien_thoai') or None;s.email=request.form.get('email') or None
 db.session.commit();flash('Da cap nhat ho so.','success');return redirect(url_for('students.detail',ma_hs=ma_hs))