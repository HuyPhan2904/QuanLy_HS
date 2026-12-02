"""Các kiểu liệt kê của Class Diagram. Mã lưu cũ được ánh xạ rõ ràng."""
from enum import Enum, IntEnum


class TrangThaiHocSinh(str, Enum):
    DANG_HOC = 'DANG_HOC'
    TAM_NGHI = 'TAM_NGHI'
    CHUYEN_TRUONG = 'CHUYEN_TRUONG'
    THOI_HOC = 'THOI_HOC'
    TOT_NGHIEP = 'TOT_NGHIEP'
    CHO_PHAN_LOP = 'CHO_PHAN_LOP'


class GioiTinh(str, Enum):
    NAM = 'NAM'
    NU = 'NU'
    KHAC = 'KHAC'


class LoaiTiepNhan(IntEnum):
    TUYEN_SINH_MOI = 1
    CHUYEN_TRUONG = 2


class PhuongThucTuyenSinh(str, Enum):
    THI_TUYEN = 'THI_TUYEN'
    XET_HOC_BA = 'XET_HOC_BA'


class KetQuaLenLop(str, Enum):
    CHO_XET = 'CHO_XET'
    DUOC_LEN_LOP = 'DUOC_LEN_LOP'
    KHONG_DUOC_LEN_LOP = 'KHONG_DUOC_LEN_LOP'


class KetQuaRenLuyen(str, Enum):
    TOT = 'TOT'
    KHA = 'KHA'
    DAT = 'DAT'
    CHUA_DAT = 'CHUA_DAT'


class TrangThaiApDung(str, Enum):
    DANG_AP_DUNG = 'DANG_AP_DUNG'
    NGUNG_AP_DUNG = 'NGUNG_AP_DUNG'


# Python không cho định danh bắt đầu bằng chữ số.
LoaiDanhGia = Enum('LoaiDanhGia', {
    '15_PHUT': '15_PHUT', 'MOT_TIET': 'MOT_TIET', 'DIEM_THI': 'DIEM_THI'
}, type=str)


class TrangThaiBangDiem(str, Enum):
    DANG_MO = 'DANG_MO'
    DA_KHOA = 'DA_KHOA'


class TrangThaiTaiKhoan(str, Enum):
    HOAT_DONG = 'HOAT_DONG'
    TAM_KHOA = 'TAM_KHOA'
    DA_KHOA = 'DA_KHOA'


LOAI_DIEM = {'15P': LoaiDanhGia['15_PHUT'], '1T': LoaiDanhGia.MOT_TIET,
             'THI': LoaiDanhGia.DIEM_THI}
TRANG_THAI_BANG_DIEM = {'MO': TrangThaiBangDiem.DANG_MO,
                        'KHOA': TrangThaiBangDiem.DA_KHOA}
