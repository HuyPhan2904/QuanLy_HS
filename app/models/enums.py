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


ENUM_LABELS = {
    'DANG_HOC': 'Đang học', 'TAM_NGHI': 'Tạm nghỉ',
    'CHUYEN_TRUONG': 'Chuyển trường', 'THOI_HOC': 'Thôi học',
    'TOT_NGHIEP': 'Tốt nghiệp', 'CHO_PHAN_LOP': 'Chờ phân lớp',
    'NAM': 'NAM', 'NU': 'NỮ', 'KHAC': 'KHÁC',
    'THI_TUYEN': 'Thi tuyển', 'XET_HOC_BA': 'Xét học bạ',
    'CHO_XET': 'Chờ xét', 'DUOC_LEN_LOP': 'Được lên lớp',
    'KHONG_DUOC_LEN_LOP': 'Không được lên lớp',
    'TOT': 'TỐT', 'KHA': 'KHÁ', 'DAT': 'ĐẠT', 'CHUA_DAT': 'CHƯA ĐẠT',
    'DANG_AP_DUNG': 'Đang áp dụng', 'NGUNG_AP_DUNG': 'Ngừng áp dụng',
    '15_PHUT': '15 phút', 'MOT_TIET': '1 tiết', 'DIEM_THI': 'Điểm thi',
    '15P': '15 phút', '1T': '1 tiết', 'THI': 'Điểm thi',
    'DANG_MO': 'Đang mở', 'MO': 'Đang mở', 'KHOA': 'Đã khóa',
    'HOAT_DONG': 'Hoạt động', 'TAM_KHOA': 'Tạm khóa', 'DA_KHOA': 'Đã khóa',
    'TAM': 'Lưu tạm', 'CHINH_THUC': 'Chính thức',
    'ADMIN': 'Quản trị viên', 'GIAO_VIEN': 'Giáo viên', 'GIAO_VU': 'Nhân viên nhà trường',
    'TUYEN_SINH_MOI': 'Tuyển sinh mới', '1': 'Tuyển sinh mới', '2': 'Chuyển trường',
}


def enum_label(value):
    if value is None:
        return ''
    if isinstance(value, Enum):
        value = value.value
    return ENUM_LABELS.get(str(value), str(value))
