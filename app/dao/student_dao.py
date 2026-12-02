"""DAO của Người 1: học sinh, lớp, phân lớp, quy định."""

from app.extensions import db
from app.models import (
    Diem, HocSinh, KhoiLop, Lop, NamHoc,
    PhanCongGiangDay, PhanLop, QuyDinh,
)


# ---------- Học sinh ----------
def get_student(ma_hs):
    return db.session.get(HocSinh, ma_hs)


def search_students(keyword=None):
    query = HocSinh.query
    if keyword:
        like = f"%{keyword.strip()}%"
        query = query.filter(
            db.or_(HocSinh.ho_ten.like(like), HocSinh.email.like(like),
                   HocSinh.so_dien_thoai.like(like))
        )
    return query.order_by(HocSinh.ho_ten).all()


def find_duplicate_student(ho_ten, ngay_sinh, exclude_id=None):
    query = HocSinh.query.filter(
        db.func.lower(HocSinh.ho_ten) == ho_ten.lower(),
        HocSinh.ngay_sinh == ngay_sinh,
    )
    if exclude_id:
        query = query.filter(HocSinh.ma_hs != exclude_id)
    return query.first()


def get_students_by_ids(ids):
    if not ids:
        return []
    return HocSinh.query.filter(HocSinh.ma_hs.in_(ids)).all()


def student_has_placement(ma_hs):
    return PhanLop.query.filter_by(ma_hs=ma_hs).first() is not None


def student_has_scores(ma_hs):
    return Diem.query.filter_by(ma_hs=ma_hs).first() is not None


def add(obj):
    db.session.add(obj)


def delete(obj):
    db.session.delete(obj)


def flush():
    db.session.flush()


def commit():
    db.session.commit()


def rollback():
    db.session.rollback()


# ---------- Quy định ----------
def get_rule(name):
    rule = db.session.get(QuyDinh, name)
    return rule.gia_tri if rule else None


def set_rule(name, value):
    rule = db.session.get(QuyDinh, name)
    if rule is None:
        db.session.add(QuyDinh(ten_quy_dinh=name, gia_tri=str(value)))
    else:
        rule.gia_tri = str(value)


# ---------- Năm học / khối ----------
def list_years():
    return NamHoc.query.order_by(NamHoc.ten_nam_hoc.desc()).all()


def list_blocks():
    return KhoiLop.query.order_by(KhoiLop.ten_khoi).all()


def get_year(ma_nam_hoc):
    return db.session.get(NamHoc, ma_nam_hoc)


def get_block(ma_khoi):
    return db.session.get(KhoiLop, ma_khoi)


# ---------- Lớp ----------
def get_class(ma_lop):
    return db.session.get(Lop, ma_lop)


def list_classes(ma_nam_hoc=None, ma_khoi=None):
    query = Lop.query
    if ma_nam_hoc:
        query = query.filter(Lop.ma_nam_hoc == ma_nam_hoc)
    if ma_khoi:
        query = query.filter(Lop.ma_khoi == ma_khoi)
    return query.order_by(Lop.ma_nam_hoc.desc(), Lop.ma_khoi, Lop.ten_lop).all()


def find_class_by_name(ten_lop, ma_nam_hoc, exclude_id=None):
    query = Lop.query.filter(
        db.func.lower(Lop.ten_lop) == ten_lop.lower(),
        Lop.ma_nam_hoc == ma_nam_hoc,
    )
    if exclude_id:
        query = query.filter(Lop.ma_lop != exclude_id)
    return query.first()


def class_size_map(ma_nam_hoc=None):
    """{ma_lop: sĩ số}."""
    query = db.session.query(PhanLop.ma_lop, db.func.count(PhanLop.ma_hs))
    if ma_nam_hoc:
        query = query.join(Lop, PhanLop.ma_lop == Lop.ma_lop).filter(
            Lop.ma_nam_hoc == ma_nam_hoc
        )
    return dict(query.group_by(PhanLop.ma_lop).all())


def students_in_class(ma_lop):
    return (
        db.session.query(HocSinh)
        .join(PhanLop, HocSinh.ma_hs == PhanLop.ma_hs)
        .filter(PhanLop.ma_lop == ma_lop)
        .order_by(HocSinh.ho_ten)
        .all()
    )


def class_has_assignments(ma_lop):
    return PhanCongGiangDay.query.filter_by(ma_lop=ma_lop).first() is not None


# ---------- Phân lớp ----------
def get_placement_in_year(ma_hs, ma_nam_hoc):
    return (
        PhanLop.query.join(Lop, PhanLop.ma_lop == Lop.ma_lop)
        .filter(PhanLop.ma_hs == ma_hs, Lop.ma_nam_hoc == ma_nam_hoc)
        .first()
    )


def unplaced_students(ma_nam_hoc):
    """Học sinh chưa có lớp trong năm học."""
    placed = (
        db.session.query(PhanLop.ma_hs)
        .join(Lop, PhanLop.ma_lop == Lop.ma_lop)
        .filter(Lop.ma_nam_hoc == ma_nam_hoc)
    )
    return (
        HocSinh.query.filter(~HocSinh.ma_hs.in_(placed))
        .order_by(HocSinh.ho_ten)
        .all()
    )