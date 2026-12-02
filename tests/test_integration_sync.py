from datetime import date,timedelta
from decimal import Decimal
from uuid import uuid4
import pytest
from app.extensions import db
from app.models import (MonHoc,KhoiMonHoc,NguoiDung,PhanLop,Lop,NamHoc,HocKy,HocSinh,ThongTinTiepNhan,LichSuKhoaBangDiem,QuyDinh,PhanCongGiangDay,CotDiem,BangDiem)
from app.services import admin_service as admin,grade_service as grade,student_service as student
from app.dao import grade_dao,student_dao
from tests.conftest import login_as,add_columns,add_all_scores


def test_canonical_models():
    from app.models.subject import MonHoc as canonical_mon, KhoiMonHoc as canonical_link
    from app.models.user import NguoiDung as canonical_user
    from pathlib import Path
    assert (canonical_mon, canonical_link, canonical_user) == (MonHoc, KhoiMonHoc, NguoiDung)
    for removed in ('mon_hoc.py', 'nguoi_dung.py'):
        assert not (Path(__file__).resolve().parents[1] / 'app/models' / removed).exists()


@pytest.mark.parametrize('path',['/students/','/classes/','/allocation/','/placements/move','/rules','/admin/','/gradebooks/','/reports/'])
def test_anonymous_cannot_access(client,path):
    assert client.get(path).status_code==302


def test_roles_and_admin_real_service(client,school):
    login_as(client,school['teacher']); assert client.get('/admin/').status_code==403; assert client.get('/students/').status_code==403
    login_as(client,school['staff']); assert client.get('/classes/').status_code==200; assert client.get('/rules').status_code==403
    login_as(client,school['admin']); assert client.get('/admin/subjects',query_string={'ma_nam_hoc':school['year'].ma_nam_hoc}).status_code==200


def new_year(school):
    today=date.today(); y=NamHoc(ten_nam_hoc='TEST-CURRENT',ngay_bat_dau=today-timedelta(days=30),ngay_ket_thuc=today+timedelta(days=300)); db.session.add(y); db.session.flush()
    h1=HocKy(ma_nam_hoc=y.ma_nam_hoc,ten_hk='HK1',ngay_bat_dau=y.ngay_bat_dau,ngay_ket_thuc=today+timedelta(days=100)); h2=HocKy(ma_nam_hoc=y.ma_nam_hoc,ten_hk='HK2',ngay_bat_dau=today+timedelta(days=101),ngay_ket_thuc=y.ngay_ket_thuc)
    l1=Lop(ma_nam_hoc=y.ma_nam_hoc,ma_khoi=school['grade'].ma_khoi,ten_lop='10A1'); l2=Lop(ma_nam_hoc=y.ma_nam_hoc,ma_khoi=school['grade'].ma_khoi,ten_lop='10A2'); db.session.add_all([h1,h2,l1,l2]); db.session.commit(); return y,h1,h2,l1,l2


def test_subject_year_and_semester_assignment(school):
    y,h1,h2,l1,l2=new_year(school); aid=school['admin'].ma_nd; mon=school['subject'].ma_mon; k=school['grade'].ma_khoi
    assert not grade_dao.is_subject_applied(k,mon,y.ma_nam_hoc)
    p=admin.yeu_cau_them_mon(aid,y.ma_nam_hoc,k,ma_mon_chon=mon); admin.xac_nhan_them_mon(aid,p,p['phien_ban_goc'])
    a=admin.phan_cong_giang_day(aid,school['teacher'].ma_nd,l1.ma_lop,mon,h1.ma_hk)
    b=admin.phan_cong_giang_day(aid,school['other'].ma_nd,l1.ma_lop,mon,h2.ma_hk)
    assert a['ma_phan_cong']!=b['ma_phan_cong'] and CotDiem.query.filter_by(ma_bang_diem=a['ma_bang_diem']).count()==3
    with pytest.raises(admin.AdminServiceError): admin.yeu_cau_go_mon(aid,mon,k,y.ma_nam_hoc)
    with pytest.raises(grade.GradeServiceError): grade.get_gradebook_data(a['ma_phan_cong'],h2.ma_hk,school['teacher'].ma_nd)


def test_shared_rule_history(school):
    before=QuyDinh.query.count(); admin.cap_nhat_quy_dinh(school['admin'].ma_nd,15,20,35)
    assert student.get_rules()['SI_SO_TOI_DA']==35 and QuyDinh.query.count()==before+1
    assert QuyDinh.query.filter(QuyDinh.hieu_luc_den.is_(None)).count()==1


def test_allocation_idempotency_and_stale(school):
    y,h1,h2,l1,l2=new_year(school); s=HocSinh(ho_ten='HS mới'); db.session.add(s); db.session.flush(); s.thong_tin_tiep_nhan=ThongTinTiepNhan(loai_tiep_nhan=1,ngay_tiep_nhan=date.today(),ma_nam_hoc=y.ma_nam_hoc,ma_khoi=l1.ma_khoi); db.session.commit()
    p=student.propose_allocation(y.ma_nam_hoc,l1.ma_khoi,[s.ma_hs],[l1.ma_lop]); rid=str(uuid4()); actor=school['staff'].ma_nd
    assert student.confirm_allocation(p['snapshot'],p['version'],rid,actor)==1
    assert student.confirm_allocation(p['snapshot'],p['version'],rid,actor)==1
    assert len(student_dao.placements_in_year(s.ma_hs,y.ma_nam_hoc))==1
    with pytest.raises(student.StudentServiceError): student.confirm_allocation(p['snapshot'],p['version'],str(uuid4()),actor)


def test_move_preserves_old_roster_and_allows_return(school):
    y,h1,h2,l1,l2=new_year(school); s=school['students'][0]; db.session.add(PhanLop(ma_hs=s.ma_hs,ma_lop=l1.ma_lop,tu_ngay=date.today()-timedelta(days=3))); db.session.commit()
    student.move_student(s.ma_hs,l2.ma_lop)
    assert s in student_dao.students_in_class(l1.ma_lop,date.today()-timedelta(days=1))
    assert s not in student_dao.students_in_class(l1.ma_lop,date.today()) and s in student_dao.students_in_class(l2.ma_lop,date.today())
    assert len(student_dao.placements_in_year(s.ma_hs,y.ma_nam_hoc))==2


def test_grade_version_and_lock_history(school):
    cols=add_columns(school); add_all_scores(school,cols); book=school['book']; version=book.phien_ban; actor=school['teacher'].ma_nd
    data=grade.get_gradebook_data(school['assignment'].ma_phan_cong,school['semester'].ma_hk,actor)
    grade.save_scores(book.ma_bang_diem,actor,[],True,version,data['roster_version'])
    with pytest.raises(grade.GradeServiceError,match='thay đổi'): grade.save_scores(book.ma_bang_diem,actor,[],False,version,data['roster_version'])
    grade.change_lock_status(book.ma_bang_diem,school['admin'].ma_nd,True); grade.change_lock_status(book.ma_bang_diem,school['admin'].ma_nd,False)
    assert LichSuKhoaBangDiem.query.filter_by(ma_bang_diem=book.ma_bang_diem).count()==2


def test_annual_average_xlsx(client,school):
    cols=add_columns(school); add_all_scores(school,cols,'7.0'); login_as(client,school['teacher'])
    response=client.get('/exports/annual-average.xlsx',query_string={'ma_lop':school['class'].ma_lop})
    assert response.status_code==200
    from io import BytesIO
    from openpyxl import load_workbook
    ws=load_workbook(BytesIO(response.data),data_only=True).active
    assert [c.value for c in ws[3]]==['STT','Họ tên','Lớp','Điểm TB HK1','Điểm TB HK2']
    assert ws.cell(4,4).value==7 and ws.cell(4,5).value is None


def test_layout_and_scores_are_atomic(school):
    cols=add_columns(school); book=school['book']; actor=school['teacher'].ma_nd
    data=grade.get_gradebook_data(school['assignment'].ma_phan_cong,school['semester'].ma_hk,actor)
    layout=[dict(id=c.ma_cot_diem,type=c.loai_diem,attempt=c.lan_thu) for c in cols]+[dict(id=-1,type='15P',attempt=2)]
    with pytest.raises(grade.GradeValidationError):
        grade.save_gradebook_layout(school['assignment'].ma_phan_cong,school['semester'].ma_hk,actor,book.phien_ban,data['roster_version'],layout,[dict(ma_hs=school['students'][0].ma_hs,ma_cot_diem=-1,gia_tri='8.25')])
    assert CotDiem.query.filter_by(ma_bang_diem=book.ma_bang_diem).count()==3
    version=book.phien_ban
    grade.save_gradebook_layout(school['assignment'].ma_phan_cong,school['semester'].ma_hk,actor,version,data['roster_version'],layout,[dict(ma_hs=school['students'][0].ma_hs,ma_cot_diem=-1,gia_tri='8.2')])
    assert CotDiem.query.filter_by(ma_bang_diem=book.ma_bang_diem).count()==4
    with pytest.raises(grade.GradeServiceError,match='cột đã có điểm'):
        grade.save_gradebook_layout(school['assignment'].ma_phan_cong,school['semester'].ma_hk,actor,book.phien_ban,data['roster_version'],layout[:-1],[])
