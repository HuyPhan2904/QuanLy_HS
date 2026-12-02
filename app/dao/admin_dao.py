"""Truy van du lieu cho cac chuc nang quan tri (UC09, UC10, UC14-16)."""

from app.extensions import db
from app.models.subject import MonHoc, KhoiMonHoc, TrangThaiApDung, khoa_ten_mon
from app.models.user import NguoiDung, VaiTro, TrangThaiTaiKhoan
from app.models.lop import KhoiLop, Lop
from app.models.nam_hoc import NamHoc
from app.models.hoc_ky import HocKy
from app.models.phan_cong_giang_day import PhanCongGiangDay
from app.models.bang_diem import BangDiem
from app.models.cot_diem import CotDiem
from app.models.quy_dinh import QuyDinh


# UC10 - Kho mon hoc va kho mon-khoi.
def lay_mon(ma_mon):
    return db.session.get(MonHoc, ma_mon)


def lay_mon_theo_ten(ten_mon):
    return MonHoc.query.filter_by(ten_mon_chuan=khoa_ten_mon(ten_mon)).first()


def lay_danh_muc_mon_hoc():
    return MonHoc.query.order_by(MonHoc.ten_mon_chuan, MonHoc.ma_mon).all()


def tim_mon_theo_ten(tu_khoa=''):
    query = MonHoc.query
    if tu_khoa:
        query = query.filter(MonHoc.ten_mon_chuan.contains(
            khoa_ten_mon(tu_khoa), autoescape=True))
    return query.order_by(MonHoc.ten_mon_chuan, MonHoc.ma_mon).all()


def lay_nam_hoc(ma_nam_hoc):
    return db.session.get(NamHoc, ma_nam_hoc)


def lay_danh_sach_nam_hoc():
    return NamHoc.query.order_by(NamHoc.ten_nam_hoc.desc()).all()


def lay_khoi(ma_khoi):
    return db.session.get(KhoiLop, ma_khoi)


def lay_danh_sach_khoi():
    return KhoiLop.query.order_by(KhoiLop.ten_khoi).all()


def lay_lien_ket_va_trang_thai(ma_mon, ma_khoi, ma_nam_hoc):
    return KhoiMonHoc.query.filter_by(ma_mon=ma_mon, ma_khoi=ma_khoi,
                                     ma_nam_hoc=ma_nam_hoc).first()


def lay_khoi_ap_dung_va_trang_thai(ds_ma_mon=None, ma_nam_hoc=None,
                                  ma_khoi=None, trang_thai=None):
    query = KhoiMonHoc.query
    if ds_ma_mon is not None:
        query = query.filter(KhoiMonHoc.ma_mon.in_(ds_ma_mon))
    if ma_nam_hoc is not None:
        query = query.filter_by(ma_nam_hoc=ma_nam_hoc)
    if ma_khoi is not None:
        query = query.filter_by(ma_khoi=ma_khoi)
    if trang_thai is not None:
        query = query.filter_by(trang_thai=trang_thai)
    return query.order_by(KhoiMonHoc.ma_nam_hoc, KhoiMonHoc.ma_khoi,
                          KhoiMonHoc.ma_mon, KhoiMonHoc.ma_ap_dung).all()


def lay_danh_sach_khoi_va_lien_ket(ma_nam_hoc):
    # Lay ca nhung khoi chua co mon hoc.
    return lay_danh_sach_khoi(), lay_khoi_ap_dung_va_trang_thai(
        ma_nam_hoc=ma_nam_hoc)


def lay_cac_khoi_dang_ap_dung(ma_mon):
    return lay_khoi_ap_dung_va_trang_thai(
        [ma_mon], trang_thai=TrangThaiApDung.DANG_AP_DUNG.value)


def kiem_tra_du_lieu_phu_thuoc(ma_mon, ma_khoi, ma_nam_hoc):
    # Schema hien tai: PhanCongGiangDay tham chieu mon va lop, khong co ma_ap_dung.
    # Lop cung khoi va nam hoc xac dinh pham vi cua lien ket can go.
    query = (PhanCongGiangDay.query.join(Lop, Lop.ma_lop == PhanCongGiangDay.ma_lop)
             .filter(PhanCongGiangDay.ma_mon == ma_mon,
                     Lop.ma_khoi == ma_khoi, Lop.ma_nam_hoc == ma_nam_hoc))
    so_phan_cong = query.count()
    so_bang_diem = (BangDiem.query.join(PhanCongGiangDay,
                    BangDiem.ma_phan_cong == PhanCongGiangDay.ma_phan_cong)
                    .join(Lop, Lop.ma_lop == PhanCongGiangDay.ma_lop)
                    .filter(PhanCongGiangDay.ma_mon == ma_mon,
                            Lop.ma_khoi == ma_khoi,
                            Lop.ma_nam_hoc == ma_nam_hoc).count())
    return {'so_phan_cong': so_phan_cong, 'so_bang_diem': so_bang_diem}


def them_mon(ten_mon):
    mon = MonHoc(ten_mon=ten_mon)
    db.session.add(mon)
    db.session.flush()
    return mon


def them_lien_ket(ma_mon, ma_khoi, ma_nam_hoc):
    lien_ket = KhoiMonHoc(ma_mon=ma_mon, ma_khoi=ma_khoi,
                          ma_nam_hoc=ma_nam_hoc)
    db.session.add(lien_ket)
    db.session.flush()
    return lien_ket


# UC14, UC15 - Tai khoan va vai tro.
def lay_nguoi_dung(ma_nd):
    return db.session.get(NguoiDung, ma_nd)


def lay_nguoi_dung_theo_ten(ten_dang_nhap):
    return NguoiDung.query.filter_by(ten_dang_nhap=ten_dang_nhap).first()


def lay_danh_sach_nguoi_dung(tu_khoa=None, vai_tro=None):
    query = NguoiDung.query
    if tu_khoa:
        query = query.filter(db.or_(
            NguoiDung.ten_dang_nhap.contains(tu_khoa, autoescape=True),
            NguoiDung.ho_ten.contains(tu_khoa, autoescape=True)))
    if vai_tro:
        query = query.filter(NguoiDung.vai_tros.any(VaiTro.ten_vai_tro == vai_tro))
    return query.order_by(NguoiDung.ma_nd).all()


def lay_danh_sach_vai_tro():
    return VaiTro.query.order_by(VaiTro.ma_vai_tro).all()


def lay_vai_tro_theo_ten(ds_ten):
    return VaiTro.query.filter(VaiTro.ten_vai_tro.in_(ds_ten)).all()


def dem_admin_hoat_dong():
    return NguoiDung.query.filter(
        NguoiDung.trang_thai == TrangThaiTaiKhoan.HOAT_DONG.value,
        NguoiDung.vai_tros.any(VaiTro.ten_vai_tro == 'ADMIN')).count()


def them_nguoi_dung(nguoi_dung):
    db.session.add(nguoi_dung)
    db.session.flush()
    return nguoi_dung


# UC16 - Phan cong giang day, su dung khoa ngoai hien co cua project.
def lay_lop(ma_lop):
    return db.session.get(Lop, ma_lop)


def lay_hoc_ky(ma_hk):
    return db.session.get(HocKy, ma_hk)


def lay_phan_cong(ma_lop, ma_mon):
    return PhanCongGiangDay.query.filter_by(ma_lop=ma_lop, ma_mon=ma_mon).first()


def lay_danh_sach_phan_cong(ma_nam_hoc=None):
    query = PhanCongGiangDay.query.join(Lop, Lop.ma_lop == PhanCongGiangDay.ma_lop)
    if ma_nam_hoc is not None:
        query = query.filter(Lop.ma_nam_hoc == ma_nam_hoc)
    return query.order_by(PhanCongGiangDay.ma_phan_cong).all()


def them_phan_cong(ma_nd, ma_lop, ma_mon):
    row = PhanCongGiangDay(ma_nd=ma_nd, ma_lop=ma_lop, ma_mon=ma_mon)
    db.session.add(row)
    db.session.flush()
    return row


def lay_bang_diem(ma_phan_cong, ma_hk):
    return BangDiem.query.filter_by(ma_phan_cong=ma_phan_cong, ma_hk=ma_hk).first()


def tao_bang_diem_mac_dinh(ma_phan_cong, ma_hk):
    row = BangDiem(ma_phan_cong=ma_phan_cong, ma_hk=ma_hk,
                   trang_thai_luu='TAM', trang_thai_khoa='MO')
    db.session.add(row)
    db.session.flush()
    for loai, he_so in [('15P', 1), ('1T', 2), ('THI', 3)]:
        db.session.add(CotDiem(ma_bang_diem=row.ma_bang_diem,
                               loai_diem=loai, lan_thu=1, he_so=he_so))
    return row


# UC09 - Schema quy dinh key-value hien tai (chua co lich su hieu luc).
def lay_quy_dinh():
    return QuyDinh.query.order_by(QuyDinh.ten_quy_dinh).all()


def luu_quy_dinh(ten, gia_tri):
    row = db.session.get(QuyDinh, ten)
    if row is None:
        row = QuyDinh(ten_quy_dinh=ten, gia_tri=str(gia_tri))
        db.session.add(row)
    else:
        row.gia_tri = str(gia_tri)
    return row


def save_changes():
    db.session.commit()


def rollback_changes():
    db.session.rollback()


# Danh muc chi doc cho giao dien quan tri.
def lay_danh_sach_lop():
    return Lop.query.order_by(Lop.ma_nam_hoc, Lop.ten_lop).all()


def lay_danh_sach_hoc_ky():
    return HocKy.query.order_by(HocKy.ma_nam_hoc, HocKy.ten_hk).all()
