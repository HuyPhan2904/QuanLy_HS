"""DAO dùng chung cho quy định, danh mục và người dùng."""
from app.extensions import db
from app.models import QuyDinh, NamHoc, HocKy, KhoiLop, Lop, NguoiDung, KhoiMonHoc


def rule_at(moment):
    return QuyDinh.query.filter(
        QuyDinh.hieu_luc_tu <= moment,
        db.or_(QuyDinh.hieu_luc_den.is_(None), QuyDinh.hieu_luc_den > moment)
    ).order_by(QuyDinh.hieu_luc_tu.desc()).first()


def add_rule(values, moment, actor):
    old = rule_at(moment)
    row = old.cap_nhat(values, moment, actor) if old else QuyDinh(**values, hieu_luc_tu=moment, ma_nd=actor)
    db.session.add(row)
    return row


def get_year(id):
    return db.session.get(NamHoc, id)


def get_user(id):
    return db.session.get(NguoiDung, id)


def get_years():
    return NamHoc.query.order_by(NamHoc.ten_nam_hoc.desc()).all()


def get_semesters(id):
    return HocKy.query.filter_by(ma_nam_hoc=id).order_by(HocKy.ten_hk).all()


def get_grades():
    return KhoiLop.query.order_by(KhoiLop.ten_khoi).all()


def get_grade(id):
    return db.session.get(KhoiLop, id)


def get_classes(id):
    return Lop.query.filter_by(ma_nam_hoc=id).all()


def get_subject_link(grade, subject, year):
    return KhoiMonHoc.query.filter_by(ma_khoi=grade, ma_mon=subject, ma_nam_hoc=year).first()


def add(obj):
    db.session.add(obj)


def flush():
    db.session.flush()
