from datetime import date
from decimal import Decimal
import pytest
from app import create_app
from app.extensions import db
from app.models import (BangDiem, CotDiem, Diem, HocKy, HocSinh, KhoiLop,
    KhoiMonHoc, Lop, MonHoc, NamHoc, NguoiDung, PhanCongGiangDay, PhanLop)

@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
                      "WTF_CSRF_ENABLED": False, "SECRET_KEY": "test-secret"})
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def school(app):
    admin = NguoiDung(ten_dang_nhap="admin", mat_khau_hash="x", ho_ten="Admin", vai_tro="ADMIN")
    teacher = NguoiDung(ten_dang_nhap="teacher", mat_khau_hash="x", ho_ten="Teacher", vai_tro="GIAO_VIEN")
    other = NguoiDung(ten_dang_nhap="other", mat_khau_hash="x", ho_ten="Other", vai_tro="GIAO_VIEN")
    year = NamHoc(ten_nam_hoc="2026-2027")
    grade = KhoiLop(ten_khoi="10")
    subject = MonHoc(ten_mon="Toán")
    db.session.add_all([admin, teacher, other, year, grade, subject]); db.session.flush()
    semester = HocKy(ma_nam_hoc=year.ma_nam_hoc, ten_hk="HK1",
                     ngay_bat_dau=date(2000, 8, 1), ngay_ket_thuc=date(2001, 1, 15))
    db.session.add(semester); db.session.flush()
    klass = Lop(ten_lop="10A1", ma_khoi=grade.ma_khoi, ma_nam_hoc=year.ma_nam_hoc)
    db.session.add(klass); db.session.flush()
    db.session.add(KhoiMonHoc(ma_khoi=grade.ma_khoi, ma_mon=subject.ma_mon))
    assignment = PhanCongGiangDay(ma_nd=teacher.ma_nd, ma_lop=klass.ma_lop, ma_mon=subject.ma_mon)
    db.session.add(assignment); db.session.flush()
    book = BangDiem(ma_phan_cong=assignment.ma_phan_cong, ma_hk=semester.ma_hk, trang_thai_luu="TAM", trang_thai_khoa="MO")
    db.session.add(book); db.session.flush()
    students = [HocSinh(ho_ten="Nguyễn An"), HocSinh(ho_ten="Trần Bình")]
    db.session.add_all(students); db.session.flush()
    placements = [PhanLop(ma_hs=s.ma_hs, ma_lop=klass.ma_lop, tu_ngay=date(2000, 8, 1)) for s in students]
    db.session.add_all(placements); db.session.commit()
    return {"admin":admin, "teacher":teacher, "other":other, "year":year, "grade":grade,
            "subject":subject, "semester":semester, "class":klass, "assignment":assignment,
            "book":book, "students":students, "placements":placements}

def add_columns(school, kinds=("15P", "1T", "THI")):
    coeff = {"15P":1, "1T":2, "THI":3}; attempts = {k:0 for k in coeff}; result=[]
    for kind in kinds:
        attempts[kind] += 1
        col = CotDiem(ma_bang_diem=school["book"].ma_bang_diem, loai_diem=kind,
                      lan_thu=attempts[kind], he_so=coeff[kind])
        db.session.add(col); db.session.flush(); result.append(col)
    db.session.commit(); return result

def add_all_scores(school, columns, value="7.00"):
    rows=[Diem(ma_cot_diem=c.ma_cot_diem, ma_hs=s.ma_hs, gia_tri=Decimal(value))
          for s in school["students"] for c in columns]
    db.session.add_all(rows); db.session.commit(); return rows

def login_as(client, user):
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user.ma_nd); sess["_fresh"] = True
