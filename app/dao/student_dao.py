"""DAO ho so, lop va lich su phan lop dung chung."""
from datetime import date
from app.extensions import db
from app.dao import common_dao
from app.models import (HocSinh, Lop, KhoiLop, NamHoc, PhanLop, Diem,
                        PhanCongGiangDay, ThongTinTiepNhan, KetQuaNamHoc, YeuCauPhanLop)


def get_student(ma_hs): return db.session.get(HocSinh, ma_hs)
def get_class(ma_lop): return db.session.get(Lop, ma_lop)
def get_year(ma_nam_hoc): return common_dao.get_year(ma_nam_hoc)
def get_block(ma_khoi): return common_dao.get_grade(ma_khoi)
def list_years(): return common_dao.get_years()
def list_blocks(): return common_dao.get_grades()
def add(obj): db.session.add(obj)
def delete(obj): db.session.delete(obj)
def flush(): db.session.flush()
def commit(): db.session.commit()
def rollback(): db.session.rollback()


def search_students(keyword=None):
    query = HocSinh.query
    if keyword:
        query = query.filter(db.or_(*(col.contains(keyword.strip(), autoescape=True) for col in (HocSinh.ho_ten, HocSinh.email, HocSinh.so_dien_thoai))))
    return query.order_by(HocSinh.ho_ten).all()


def find_duplicate_student(name,birth,exclude_id=None):
    return next((s for s in HocSinh.query.filter_by(ngay_sinh=birth).all()
                 if s.ma_hs!=exclude_id and ' '.join(s.ho_ten.split()).casefold()==name.casefold()),None)


def list_classes(ma_nam_hoc=None, ma_khoi=None):
    query=Lop.query
    if ma_nam_hoc: query=query.filter_by(ma_nam_hoc=ma_nam_hoc)
    if ma_khoi: query=query.filter_by(ma_khoi=ma_khoi)
    return query.order_by(Lop.ma_nam_hoc,Lop.ma_khoi,Lop.ten_lop).all()


def find_class_by_name(name, year, exclude_id=None):
    return next((l for l in list_classes(year) if l.ma_lop!=exclude_id and l.ten_lop.casefold()==name.casefold()),None)


def active_filter(on):
    return (db.or_(PhanLop.tu_ngay.is_(None),PhanLop.tu_ngay<=on), db.or_(PhanLop.den_ngay.is_(None),PhanLop.den_ngay>=on))


def placements_in_year(ma_hs,year):
    return PhanLop.query.join(Lop,Lop.ma_lop==PhanLop.ma_lop).filter(PhanLop.ma_hs==ma_hs,Lop.ma_nam_hoc==year).all()


def get_placement_in_year(ma_hs,year,on=None):
    return PhanLop.query.join(Lop,Lop.ma_lop==PhanLop.ma_lop).filter(PhanLop.ma_hs==ma_hs,Lop.ma_nam_hoc==year,*active_filter(on or date.today())).one_or_none()


def students_in_class(ma_lop,on=None):
    return HocSinh.query.join(PhanLop,PhanLop.ma_hs==HocSinh.ma_hs).filter(PhanLop.ma_lop==ma_lop,*active_filter(on or date.today())).distinct().order_by(HocSinh.ho_ten).all()


def class_size_map(year=None,on=None):
    q=db.session.query(PhanLop.ma_lop,db.func.count(db.distinct(PhanLop.ma_hs))).filter(*active_filter(on or date.today()))
    if year: q=q.join(Lop,Lop.ma_lop==PhanLop.ma_lop).filter(Lop.ma_nam_hoc==year)
    return dict(q.group_by(PhanLop.ma_lop).all())


def placements_for_class(ma_lop): return PhanLop.query.filter_by(ma_lop=ma_lop).all()
def all_results(ma_hs): return KetQuaNamHoc.query.filter_by(ma_hs=ma_hs).all()
def get_result(ma_hs,year): return KetQuaNamHoc.query.filter_by(ma_hs=ma_hs,ma_nam_hoc=year).first()
def get_request(id): return db.session.get(YeuCauPhanLop,id)
def student_has_placement(id): return PhanLop.query.filter_by(ma_hs=id).first() is not None
def student_has_scores(id): return Diem.query.filter_by(ma_hs=id).first() is not None
def class_has_assignments(id): return PhanCongGiangDay.query.filter_by(ma_lop=id).first() is not None


def current_placement(student_id,on):
    return PhanLop.query.join(Lop,Lop.ma_lop==PhanLop.ma_lop).join(NamHoc,NamHoc.ma_nam_hoc==Lop.ma_nam_hoc).filter(PhanLop.ma_hs==student_id,*active_filter(on),NamHoc.ngay_bat_dau<=on,NamHoc.ngay_ket_thuc>=on).first()


def all_placements(student_id):
    return db.session.query(PhanLop,Lop,NamHoc).join(Lop,Lop.ma_lop==PhanLop.ma_lop).join(NamHoc,NamHoc.ma_nam_hoc==Lop.ma_nam_hoc).filter(PhanLop.ma_hs==student_id).order_by(NamHoc.ten_nam_hoc,PhanLop.tu_ngay).all()


def get_placement(id): return db.session.get(PhanLop,id)


def move_candidates(year, on):
    """Danh sach dang hoc co lich phan lop hop le, khong co lich tuong lai."""
    future = db.session.query(PhanLop.ma_hs).join(Lop).filter(
        Lop.ma_nam_hoc == year, PhanLop.tu_ngay > on)
    return (db.session.query(HocSinh, PhanLop.ma_lop)
            .join(PhanLop, PhanLop.ma_hs == HocSinh.ma_hs)
            .join(Lop, Lop.ma_lop == PhanLop.ma_lop)
            .filter(Lop.ma_nam_hoc == year, *active_filter(on),
                    PhanLop.tu_ngay < on,
                    HocSinh.trang_thai.in_(['DANG_HOC', 'CHO_PHAN_LOP']),
                    ~HocSinh.ma_hs.in_(future)).order_by(HocSinh.ho_ten, HocSinh.ma_hs).all())


def current_class_map(on):
    """Lay lop hien tai cho trang ho so trong mot truy van."""
    rows = (db.session.query(PhanLop.ma_hs, Lop.ten_lop, NamHoc.ten_nam_hoc, KhoiLop.ten_khoi)
            .join(Lop, Lop.ma_lop == PhanLop.ma_lop)
            .join(NamHoc, NamHoc.ma_nam_hoc == Lop.ma_nam_hoc)
            .join(KhoiLop, KhoiLop.ma_khoi == Lop.ma_khoi)
            .filter(*active_filter(on), NamHoc.ngay_bat_dau <= on, NamHoc.ngay_ket_thuc >= on)
            .order_by(NamHoc.ten_nam_hoc, Lop.ten_lop).all())
    return {sid: dict(lop=lop, year=year, grade=grade) for sid, lop, year, grade in rows}
