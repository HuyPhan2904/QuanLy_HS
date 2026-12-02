from datetime import date,datetime
from decimal import Decimal
import pytest
from app import create_app
from app.extensions import db
from app.models import (BangDiem,CotDiem,Diem,HocKy,HocSinh,KhoiLop,KhoiMonHoc,Lop,MonHoc,NamHoc,NguoiDung,PhanCongGiangDay,PhanLop,VaiTro,LichSuQuyDinh)

@pytest.fixture
def app():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','WTF_CSRF_ENABLED':False,'SECRET_KEY':'test-secret'})
    with app.app_context():
        # Unit tests use only temporary in-memory SQLite. Production uses Alembic.
        db.create_all()
        yield app
        db.session.remove(); db.drop_all()

@pytest.fixture
def client(app): return app.test_client()

@pytest.fixture
def school(app):
    roles={r:VaiTro(ten_vai_tro=r) for r in ('ADMIN','GIAO_VIEN','GIAO_VU')}; db.session.add_all(roles.values())
    admin=NguoiDung(ten_dang_nhap='admin',mat_khau_hash='x',ho_ten='Admin',vai_tros=[roles['ADMIN']]); teacher=NguoiDung(ten_dang_nhap='teacher',mat_khau_hash='x',ho_ten='Teacher',vai_tros=[roles['GIAO_VIEN']]); other=NguoiDung(ten_dang_nhap='other',mat_khau_hash='x',ho_ten='Other',vai_tros=[roles['GIAO_VIEN']]); staff=NguoiDung(ten_dang_nhap='staff',mat_khau_hash='x',ho_ten='Staff',vai_tros=[roles['GIAO_VU']])
    year=NamHoc(ten_nam_hoc='2000-2001',ngay_bat_dau=date(2000,8,1),ngay_ket_thuc=date(2001,5,31)); grade=KhoiLop(ten_khoi='10'); subject=MonHoc(ten_mon='Toán')
    db.session.add_all([admin,teacher,other,staff,year,grade,subject,LichSuQuyDinh(tuoi_toi_thieu=15,tuoi_toi_da=20,si_so_toi_da=40,hieu_luc_tu=datetime(2000,1,1))]); db.session.flush()
    semester=HocKy(ma_nam_hoc=year.ma_nam_hoc,ten_hk='HK1',ngay_bat_dau=date(2000,8,1),ngay_ket_thuc=date(2001,1,15)); semester2=HocKy(ma_nam_hoc=year.ma_nam_hoc,ten_hk='HK2',ngay_bat_dau=date(2001,1,16),ngay_ket_thuc=date(2001,5,31)); db.session.add_all([semester,semester2]); db.session.flush()
    klass=Lop(ten_lop='10A1',ma_khoi=grade.ma_khoi,ma_nam_hoc=year.ma_nam_hoc); link=KhoiMonHoc(ma_khoi=grade.ma_khoi,ma_mon=subject.ma_mon,ma_nam_hoc=year.ma_nam_hoc); db.session.add_all([klass,link]); db.session.flush()
    assignment=PhanCongGiangDay(ma_nd=teacher.ma_nd,ma_lop=klass.ma_lop,ma_mon=subject.ma_mon,ma_hk=semester.ma_hk,ma_ap_dung=link.ma_ap_dung); db.session.add(assignment); db.session.flush()
    book=BangDiem(ma_phan_cong=assignment.ma_phan_cong,ma_hk=semester.ma_hk,trang_thai_luu='TAM',trang_thai_khoa='MO'); db.session.add(book); db.session.flush()
    students=[HocSinh(ho_ten='Nguyễn An'),HocSinh(ho_ten='Trần Bình')]; db.session.add_all(students); db.session.flush(); placements=[PhanLop(ma_hs=s.ma_hs,ma_lop=klass.ma_lop,tu_ngay=date(2000,8,1)) for s in students]; db.session.add_all(placements); db.session.commit()
    return dict(admin=admin,teacher=teacher,other=other,staff=staff,year=year,grade=grade,subject=subject,semester=semester,semester2=semester2,**{'class':klass},link=link,assignment=assignment,book=book,students=students,placements=placements)

def add_columns(school,kinds=('15P','1T','THI')):
    coeff={'15P':1,'1T':2,'THI':3}; attempts={k:0 for k in coeff}; result=[]
    for kind in kinds:
        attempts[kind]+=1; c=CotDiem(ma_bang_diem=school['book'].ma_bang_diem,loai_diem=kind,lan_thu=attempts[kind],he_so=coeff[kind]); db.session.add(c); db.session.flush(); result.append(c)
    db.session.commit(); return result

def add_all_scores(school,columns,value='7.00'):
    rows=[Diem(ma_cot_diem=c.ma_cot_diem,ma_hs=s.ma_hs,gia_tri=Decimal(value)) for s in school['students'] for c in columns]; db.session.add_all(rows); db.session.commit(); return rows

def login_as(client,user):
    with client.session_transaction() as sess: sess['_user_id']=str(user.ma_nd); sess['_fresh']=True
