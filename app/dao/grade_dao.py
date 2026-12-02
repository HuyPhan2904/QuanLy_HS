"""Truy vấn dữ liệu cho các chức năng điểm số và báo cáo."""
from app.extensions import db
from app.models import (
    BangDiem, CotDiem, Diem, HocKy, HocSinh, KhoiLop, KhoiMonHoc,
    LichSuDiem, Lop, MonHoc, NamHoc, PhanCongGiangDay, PhanLop,
)


def get_teacher_assignments(ma_nd):
    return (db.session.query(PhanCongGiangDay, Lop, MonHoc)
            .join(Lop, Lop.ma_lop == PhanCongGiangDay.ma_lop)
            .join(MonHoc, MonHoc.ma_mon == PhanCongGiangDay.ma_mon)
            .filter(PhanCongGiangDay.ma_nd == ma_nd)
            .order_by(Lop.ten_lop, MonHoc.ten_mon).all())


def get_all_assignments():
    return (db.session.query(PhanCongGiangDay, Lop, MonHoc)
            .join(Lop, Lop.ma_lop == PhanCongGiangDay.ma_lop)
            .join(MonHoc, MonHoc.ma_mon == PhanCongGiangDay.ma_mon)
            .order_by(Lop.ten_lop, MonHoc.ten_mon).all())


def get_semesters():
    return db.session.query(HocKy, NamHoc).join(NamHoc, NamHoc.ma_nam_hoc == HocKy.ma_nam_hoc).all()


def get_report_years():
    return NamHoc.query.order_by(NamHoc.ten_nam_hoc).all()


def get_report_semesters(ma_nam_hoc):
    return HocKy.query.filter_by(ma_nam_hoc=ma_nam_hoc).order_by(HocKy.ten_hk).all()


def get_subjects():
    return MonHoc.query.order_by(MonHoc.ten_mon).all()


def get_classes_for_subject(ma_nam_hoc, ma_mon):
    return (db.session.query(Lop, KhoiLop)
            .join(KhoiLop, KhoiLop.ma_khoi == Lop.ma_khoi)
            .join(KhoiMonHoc, KhoiMonHoc.ma_khoi == Lop.ma_khoi)
            .filter(Lop.ma_nam_hoc == ma_nam_hoc, KhoiMonHoc.ma_mon == ma_mon)
            .order_by(Lop.ten_lop).all())


def get_students_in_class_at_date(ma_lop, ngay_thong_ke):
    query = (db.session.query(HocSinh)
             .join(PhanLop, PhanLop.ma_hs == HocSinh.ma_hs)
             .filter(PhanLop.ma_lop == ma_lop))
    # Các dòng phân lớp cũ chưa có ngày được xem là dữ liệu hiện hành.
    query = query.filter(
        db.or_(PhanLop.tu_ngay.is_(None), PhanLop.tu_ngay <= ngay_thong_ke),
        db.or_(PhanLop.den_ngay.is_(None), PhanLop.den_ngay >= ngay_thong_ke),
    )
    return query.order_by(HocSinh.ho_ten).all()


def get_assignment_for_class_subject(ma_lop, ma_mon):
    return PhanCongGiangDay.query.filter_by(ma_lop=ma_lop, ma_mon=ma_mon).first()


def get_assignment_context(ma_phan_cong, ma_hk):
    return (db.session.query(PhanCongGiangDay, Lop, MonHoc, HocKy, NamHoc)
            .join(Lop, Lop.ma_lop == PhanCongGiangDay.ma_lop)
            .join(MonHoc, MonHoc.ma_mon == PhanCongGiangDay.ma_mon)
            .join(HocKy, HocKy.ma_hk == ma_hk)
            .join(NamHoc, NamHoc.ma_nam_hoc == HocKy.ma_nam_hoc)
            .filter(PhanCongGiangDay.ma_phan_cong == ma_phan_cong).first())


def get_gradebook_context(ma_bang_diem):
    return (db.session.query(BangDiem, PhanCongGiangDay, Lop, MonHoc, HocKy, NamHoc)
            .join(PhanCongGiangDay, PhanCongGiangDay.ma_phan_cong == BangDiem.ma_phan_cong)
            .join(Lop, Lop.ma_lop == PhanCongGiangDay.ma_lop)
            .join(MonHoc, MonHoc.ma_mon == PhanCongGiangDay.ma_mon)
            .join(HocKy, HocKy.ma_hk == BangDiem.ma_hk)
            .join(NamHoc, NamHoc.ma_nam_hoc == HocKy.ma_nam_hoc)
            .filter(BangDiem.ma_bang_diem == ma_bang_diem).first())


def get_gradebook(ma_phan_cong, ma_hk):
    return BangDiem.query.filter_by(ma_phan_cong=ma_phan_cong, ma_hk=ma_hk).first()


def get_students_in_class(ma_lop):
    return (db.session.query(HocSinh).join(PhanLop, PhanLop.ma_hs == HocSinh.ma_hs)
            .filter(PhanLop.ma_lop == ma_lop).order_by(HocSinh.ho_ten).all())


def get_grade_columns(ma_bang_diem):
    order = db.case((CotDiem.loai_diem == '15P', 1), (CotDiem.loai_diem == '1T', 2), else_=3)
    return CotDiem.query.filter_by(ma_bang_diem=ma_bang_diem).order_by(order, CotDiem.lan_thu).all()


def get_scores_by_gradebook(ma_bang_diem):
    return (db.session.query(Diem).join(CotDiem, CotDiem.ma_cot_diem == Diem.ma_cot_diem)
            .filter(CotDiem.ma_bang_diem == ma_bang_diem).all())


def get_score(ma_cot_diem, ma_hs):
    return Diem.query.filter_by(ma_cot_diem=ma_cot_diem, ma_hs=ma_hs).first()


def is_subject_applied(ma_khoi, ma_mon):
    return KhoiMonHoc.query.filter_by(ma_khoi=ma_khoi, ma_mon=ma_mon).first() is not None


def create_gradebook(assignment, semester):
    row = BangDiem(ma_phan_cong=assignment.ma_phan_cong, ma_hk=semester.ma_hk,
                   trang_thai_luu='TAM', trang_thai_khoa='MO')
    db.session.add(row)
    db.session.flush()
    return row


def create_grade_column(gradebook_id, grade_type, attempt, coefficient):
    row = CotDiem(ma_bang_diem=gradebook_id, loai_diem=grade_type, lan_thu=attempt, he_so=coefficient)
    db.session.add(row)
    db.session.flush()
    return row


def add_score(score): db.session.add(score)
def add_score_history(history): db.session.add(history)
def get_column_score_count(ma_cot_diem): return Diem.query.filter_by(ma_cot_diem=ma_cot_diem).count()
def save_changes(): db.session.commit()
def rollback_changes(): db.session.rollback()


def get_score_history(ma_bang_diem):
    return (db.session.query(LichSuDiem, Diem, CotDiem, HocSinh)
            .join(Diem, Diem.ma_diem == LichSuDiem.ma_diem)
            .join(CotDiem, CotDiem.ma_cot_diem == Diem.ma_cot_diem)
            .join(HocSinh, HocSinh.ma_hs == Diem.ma_hs)
            .filter(CotDiem.ma_bang_diem == ma_bang_diem)
            .order_by(LichSuDiem.thay_doi_luc.desc()).all())
