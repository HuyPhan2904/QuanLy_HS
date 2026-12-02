from app.extensions import db
from app.models import LichSuQuyDinh, QuyDinh, NamHoc, HocKy, KhoiLop, Lop, NguoiDung, KhoiMonHoc


def rule_at(moment):
    return LichSuQuyDinh.query.filter(LichSuQuyDinh.hieu_luc_tu <= moment, db.or_(LichSuQuyDinh.hieu_luc_den.is_(None), LichSuQuyDinh.hieu_luc_den > moment)).order_by(LichSuQuyDinh.hieu_luc_tu.desc()).first()


def add_rule(values, moment, actor):
    old = rule_at(moment)
    if old:
        old.hieu_luc_den = moment
    db.session.add(LichSuQuyDinh(**values, hieu_luc_tu=moment, ma_nd=actor))
    for key,value in values.items():
        row = db.session.get(QuyDinh,key.upper())
        if row is None:
            db.session.add(QuyDinh(ten_quy_dinh=key.upper(),gia_tri=str(value)))
        else:
            row.gia_tri = str(value)


def get_year(id): return db.session.get(NamHoc,id)
def get_user(id): return db.session.get(NguoiDung,id)
def get_years(): return NamHoc.query.order_by(NamHoc.ten_nam_hoc.desc()).all()
def get_semesters(id): return HocKy.query.filter_by(ma_nam_hoc=id).order_by(HocKy.ten_hk).all()
def get_grades(): return KhoiLop.query.order_by(KhoiLop.ten_khoi).all()
def get_classes(id): return Lop.query.filter_by(ma_nam_hoc=id).all()
def get_subject_link(grade,subject,year): return KhoiMonHoc.query.filter_by(ma_khoi=grade,ma_mon=subject,ma_nam_hoc=year).first()
def add(obj): db.session.add(obj)
def flush(): db.session.flush()
