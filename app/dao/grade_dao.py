"""DAO dung chung cho phan cong, nhap diem, bao cao va xuat diem."""
from app.extensions import db
from app.models import (KetQuaMonHoc, YeuCauLuuDiem, BangDiem,CotDiem,Diem,HocKy,HocSinh,KhoiLop,KhoiMonHoc,
    LichSuDiem,LichSuKhoaBangDiem,Lop,MonHoc,NamHoc,PhanCongGiangDay,PhanLop)
from app.dao import student_dao, common_dao


def get_teacher_assignments(ma_nd):
    return db.session.query(PhanCongGiangDay,Lop,MonHoc).join(Lop,Lop.ma_lop==PhanCongGiangDay.ma_lop).join(MonHoc,MonHoc.ma_mon==PhanCongGiangDay.ma_mon).filter(PhanCongGiangDay.ma_nd==ma_nd).order_by(Lop.ten_lop,MonHoc.ten_mon).all()

def get_all_assignments():
    return db.session.query(PhanCongGiangDay,Lop,MonHoc).join(Lop,Lop.ma_lop==PhanCongGiangDay.ma_lop).join(MonHoc,MonHoc.ma_mon==PhanCongGiangDay.ma_mon).all()

def get_semesters(): return db.session.query(HocKy,NamHoc).join(NamHoc,NamHoc.ma_nam_hoc==HocKy.ma_nam_hoc).all()
def get_report_years(): return common_dao.get_years()
def get_report_semesters(year): return common_dao.get_semesters(year)
def get_subjects(): return MonHoc.query.order_by(MonHoc.ten_mon).all()
def get_semester(id): return db.session.get(HocKy,id)
def get_class(id): return student_dao.get_class(id)
def get_classes_for_subject(year,subject):
    return db.session.query(Lop,KhoiLop).join(KhoiLop,KhoiLop.ma_khoi==Lop.ma_khoi).join(KhoiMonHoc,db.and_(KhoiMonHoc.ma_khoi==Lop.ma_khoi,KhoiMonHoc.ma_nam_hoc==Lop.ma_nam_hoc)).filter(Lop.ma_nam_hoc==year,KhoiMonHoc.ma_mon==subject,KhoiMonHoc.trang_thai=='DANG_AP_DUNG').order_by(Lop.ten_lop).all()
def get_students_in_class_at_date(id,on): return student_dao.students_in_class(id,on)
def get_students_in_class(id): return student_dao.students_in_class(id)
def get_assignment_for_class_subject(lop,mon,hk): return PhanCongGiangDay.query.filter_by(ma_lop=lop,ma_mon=mon,ma_hk=hk).first()


def get_assignment_context(id,hk):
    return db.session.query(PhanCongGiangDay,Lop,MonHoc,HocKy,NamHoc).join(Lop,Lop.ma_lop==PhanCongGiangDay.ma_lop).join(MonHoc,MonHoc.ma_mon==PhanCongGiangDay.ma_mon).join(HocKy,HocKy.ma_hk==PhanCongGiangDay.ma_hk).join(NamHoc,NamHoc.ma_nam_hoc==HocKy.ma_nam_hoc).filter(PhanCongGiangDay.ma_phan_cong==id,HocKy.ma_hk==hk).first()


def get_gradebook_context(id):
    return db.session.query(BangDiem,PhanCongGiangDay,Lop,MonHoc,HocKy,NamHoc).join(PhanCongGiangDay,PhanCongGiangDay.ma_phan_cong==BangDiem.ma_phan_cong).join(Lop,Lop.ma_lop==PhanCongGiangDay.ma_lop).join(MonHoc,MonHoc.ma_mon==PhanCongGiangDay.ma_mon).join(HocKy,HocKy.ma_hk==BangDiem.ma_hk).join(NamHoc,NamHoc.ma_nam_hoc==HocKy.ma_nam_hoc).filter(BangDiem.ma_bang_diem==id).first()

def get_gradebook(pc,hk): return BangDiem.query.filter_by(ma_phan_cong=pc,ma_hk=hk).first()
def get_grade_columns(id): return CotDiem.query.filter_by(ma_bang_diem=id).order_by(db.case((CotDiem.loai_diem=='15P',1),(CotDiem.loai_diem=='1T',2),else_=3),CotDiem.lan_thu).all()
def get_scores_by_gradebook(id): return Diem.query.join(CotDiem,CotDiem.ma_cot_diem==Diem.ma_cot_diem).filter(CotDiem.ma_bang_diem==id).all()
def get_score(col,hs): return Diem.query.filter_by(ma_cot_diem=col,ma_hs=hs).first()
def is_subject_applied(grade,subject,year):
    row=common_dao.get_subject_link(grade,subject,year)
    return bool(row and row.trang_thai=='DANG_AP_DUNG')
def get_applied_subjects(grade,year): return KhoiMonHoc.query.filter_by(ma_khoi=grade,ma_nam_hoc=year,trang_thai='DANG_AP_DUNG').all()


def create_gradebook(assignment,semester):
    row=BangDiem(ma_phan_cong=assignment.ma_phan_cong,ma_hk=semester.ma_hk,trang_thai_luu='TAM',trang_thai_khoa='MO'); db.session.add(row); db.session.flush(); return row

def create_grade_column(id,kind,attempt,coefficient):
    row=CotDiem(ma_bang_diem=id,loai_diem=kind,lan_thu=attempt,he_so=coefficient); db.session.add(row); db.session.flush(); return row

def create_default_gradebook(pc,hk):
    row=BangDiem(ma_phan_cong=pc,ma_hk=hk,trang_thai_luu='TAM',trang_thai_khoa='MO'); db.session.add(row); db.session.flush()
    for kind,coeff in [('15P',1),('1T',2),('THI',3)]: create_grade_column(row.ma_bang_diem,kind,1,coeff)
    return row

def add_score(score): db.session.add(score)
def add_score_history(history): db.session.add(history)
def add_lock_history(history): db.session.add(history)
def get_column_score_count(id): return Diem.query.filter_by(ma_cot_diem=id).count()
def save_changes(): db.session.commit()
def rollback_changes(): db.session.rollback()
def flush(): db.session.flush()
def delete(obj): db.session.delete(obj)

def get_score_history(id):
    return db.session.query(LichSuDiem,Diem,CotDiem,HocSinh).join(Diem,Diem.ma_diem==LichSuDiem.ma_diem).join(CotDiem,CotDiem.ma_cot_diem==Diem.ma_cot_diem).join(HocSinh,HocSinh.ma_hs==Diem.ma_hs).filter(CotDiem.ma_bang_diem==id).order_by(LichSuDiem.thay_doi_luc.desc()).all()


def transfer_scores(sid,lop,mon,hk,year,on):
    # Chi goi y diem lop cu trong cung HK, khong tu dong copy/ghi de.
    old=student_dao.placements_in_year(sid,year)
    ids={p.ma_lop for p in old if p.ma_lop!=lop and p.den_ngay and p.den_ngay<on}
    if not ids: return []
    return db.session.query(Lop,CotDiem,Diem).join(PhanCongGiangDay,PhanCongGiangDay.ma_lop==Lop.ma_lop).join(BangDiem,BangDiem.ma_phan_cong==PhanCongGiangDay.ma_phan_cong).join(CotDiem,CotDiem.ma_bang_diem==BangDiem.ma_bang_diem).join(Diem,Diem.ma_cot_diem==CotDiem.ma_cot_diem).filter(Lop.ma_lop.in_(ids),PhanCongGiangDay.ma_mon==mon,BangDiem.ma_hk==hk,Diem.ma_hs==sid).all()


def has_unknown_roster_dates(class_id,on):
    return PhanLop.query.filter(PhanLop.ma_lop==class_id,PhanLop.tu_ngay.is_(None),db.or_(PhanLop.den_ngay.is_(None),PhanLop.den_ngay>=on)).first() is not None


def ensure_subject_results(book_id, students):
    existing = {r.ma_hs for r in KetQuaMonHoc.query.filter_by(ma_bang_diem=book_id).all()}
    for student in students:
        if student.ma_hs not in existing:
            db.session.add(KetQuaMonHoc(ma_bang_diem=book_id, ma_hs=student.ma_hs))


def get_save_request(request_id):
    return db.session.get(YeuCauLuuDiem, request_id)


def add_save_request(row):
    db.session.add(row)
