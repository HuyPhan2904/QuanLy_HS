
from app.extensions import db
from app.models import (
    BangDiem,
    CotDiem,
    Diem,
    HocKy,
    HocSinh,
    Lop,
    MonHoc,
    NamHoc,
    PhanCongGiangDay,
    PhanLop,
)


def get_gradebook(ma_bang_diem):
    return db.session.get(BangDiem, ma_bang_diem)


def get_gradebook_context(ma_bang_diem):
    """Lấy thông tin bảng điểm, lớp, môn, học kỳ và năm học."""
    return (
        db.session.query(
            BangDiem,
            PhanCongGiangDay,
            Lop,
            MonHoc,
            HocKy,
            NamHoc,
        )
        .join(
            PhanCongGiangDay,
            BangDiem.ma_phan_cong == PhanCongGiangDay.ma_phan_cong,
        )
        .join(Lop, PhanCongGiangDay.ma_lop == Lop.ma_lop)
        .join(MonHoc, PhanCongGiangDay.ma_mon == MonHoc.ma_mon)
        .join(HocKy, BangDiem.ma_hk == HocKy.ma_hk)
        .join(NamHoc, HocKy.ma_nam_hoc == NamHoc.ma_nam_hoc)
        .filter(BangDiem.ma_bang_diem == ma_bang_diem)
        .first()
    )


def get_students_in_class(ma_lop):
    return (
        db.session.query(HocSinh)
        .join(PhanLop, HocSinh.ma_hs == PhanLop.ma_hs)
        .filter(PhanLop.ma_lop == ma_lop)
        .order_by(HocSinh.ma_hs)
        .all()
    )


def get_grade_columns(ma_bang_diem):
    return (
        CotDiem.query
        .filter_by(ma_bang_diem=ma_bang_diem)
        .order_by(CotDiem.loai_diem, CotDiem.lan_thu)
        .all()
    )


def get_scores_by_gradebook(ma_bang_diem):
    return (
        db.session.query(Diem)
        .join(CotDiem, Diem.ma_cot_diem == CotDiem.ma_cot_diem)
        .filter(CotDiem.ma_bang_diem == ma_bang_diem)
        .all()
    )


def get_score(ma_cot_diem, ma_hs):
    return Diem.query.filter_by(
        ma_cot_diem=ma_cot_diem,
        ma_hs=ma_hs,
    ).first()


def add_score(score):
    db.session.add(score)


def add_score_history(history):
    db.session.add(history)


def save_changes():
    db.session.commit()


def rollback_changes():
    db.session.rollback()
