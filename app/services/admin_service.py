
from contextlib import contextmanager
from datetime import date, datetime
from functools import wraps

from flask import current_app
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm.exc import StaleDataError

from app.extensions import db
from app.services.common_service import current_rules, update_rules, CommonError
from app.dao import admin_dao as dao
from app.models.subject import TrangThaiApDung, chuan_hoa_ten_mon
from app.models.user import NguoiDung, TrangThaiTaiKhoan


DANG_AP_DUNG = TrangThaiApDung.DANG_AP_DUNG.value
NGUNG_AP_DUNG = TrangThaiApDung.NGUNG_AP_DUNG.value
HOAT_DONG = TrangThaiTaiKhoan.HOAT_DONG.value
VAI_TRO = ('ADMIN', 'GIAO_VIEN', 'GIAO_VU')


class AdminServiceError(ValueError):
    def __init__(self, message, code='INVALID_DATA', status=400):
        super().__init__(message)
        self.code = code
        self.status = status


def _ma(value, ten):
    if isinstance(value, bool) or not (isinstance(value, int) or
            isinstance(value, str) and value.isascii() and value.isdigit()):
        raise AdminServiceError(f'{ten} không hợp lệ.')
    try:
        value = int(value)
    except ValueError as exc:
        raise AdminServiceError(f'{ten} không hợp lệ.') from exc
    if value <= 0 or value > 2147483647:
        raise AdminServiceError(f'{ten} không hợp lệ.')
    return value


def _bat_buoc(row, ten):
    if row is None:
        raise AdminServiceError(f'Không tìm thấy {ten}.', 'NOT_FOUND', 404)
    return row


def _kiem_tra_quyen(ma_admin):
    u = dao.lay_nguoi_dung(_ma(ma_admin, 'Mã người quản trị'))
    if u is None or not u.is_active or not u.has_role('ADMIN'):
        raise AdminServiceError('Chỉ quản trị viên đang hoạt động được phép thao tác.',
                                'FORBIDDEN', 403)
    return u


def _du_lieu_thay_doi():
    raise AdminServiceError('Dữ liệu đã thay đổi. Hãy tải lại và xác nhận lại.',
                            'STALE_DATA', 409)


def _loi_csdl(exc):
    if isinstance(exc, StaleDataError):
        _du_lieu_thay_doi()
    if isinstance(exc, IntegrityError):
        raise AdminServiceError('Dữ liệu bị trùng hoặc vi phạm ràng buộc. Hãy tải lại.',
                                'INTEGRITY_ERROR', 409) from exc
    raise AdminServiceError('Không thể đọc hoặc lưu dữ liệu. Hãy thử lại.',
                            'DATABASE_ERROR', 503) from exc


def _chi_doc(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SQLAlchemyError as exc:
            dao.rollback_changes()
            _loi_csdl(exc)
    return wrapper


@contextmanager
def _giao_dich():
    from app.services.transaction import write_transaction
    if db.session.new or db.session.dirty or db.session.deleted:
        raise AdminServiceError('Có dữ liệu chưa lưu trong phiên làm việc.','TRANSACTION_BUSY',409)
    try:
        with write_transaction(): yield
    except SQLAlchemyError as exc:
        _loi_csdl(exc)



def _ngay(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise ValueError('Thiếu ngày.')


def _kiem_tra_nam_hoc(ma_nam_hoc, cho_phep_ghi=False):
    nam = _bat_buoc(dao.lay_nam_hoc(_ma(ma_nam_hoc, 'Năm học')), 'năm học')
    if cho_phep_ghi:
        bat_dau = nam.ngay_bat_dau
        ket_thuc = nam.ngay_ket_thuc
        try:
            bat_dau, ket_thuc = _ngay(bat_dau), _ngay(ket_thuc)
            if bat_dau > ket_thuc:
                raise ValueError('Sai khoảng thời gian.')
        except (ValueError, TypeError) as exc:
            raise AdminServiceError('Chưa thiết lập ngày bắt đầu/kết thúc năm học.',
                                    'YEAR_DATES_REQUIRED', 409) from exc
        if date.today() > ket_thuc:
            raise AdminServiceError('Năm học đã kết thúc, không được thay đổi môn áp dụng.',
                                    'YEAR_ENDED', 409)
    return nam


def _kiem_tra_khoi(ma_khoi):
    return _bat_buoc(dao.lay_khoi(_ma(ma_khoi, 'Khối lớp')), 'khối lớp')


def _mon_dict(m):
    return {'ma_mon': m.ma_mon, 'ten_mon': m.ten_mon, 'phien_ban': m.phien_ban}


def _lien_ket_dict(k):
    return {'ma_ap_dung': k.ma_ap_dung, 'ma_mon': k.ma_mon,
            'ma_khoi': k.ma_khoi, 'ten_khoi': k.khoi_lop.ten_khoi,
            'ma_nam_hoc': k.ma_nam_hoc, 'ten_nam_hoc': k.nam_hoc.ten_nam_hoc,
            'trang_thai': k.trang_thai, 'phien_ban': k.phien_ban}


def _ten_mon(value):
    try:
        return chuan_hoa_ten_mon(value)
    except ValueError as exc:
        raise AdminServiceError(str(exc)) from exc


def _tu_khoa(value):
    if value is None:
        return ''
    if not isinstance(value, str) or len(value) > 500:
        raise AdminServiceError('Từ khóa không hợp lệ.')
    return value.strip()


@_chi_doc
def tai_danh_muc_va_pham_vi(ma_admin, ma_nam_hoc):
    _kiem_tra_quyen(ma_admin)
    nam = _kiem_tra_nam_hoc(ma_nam_hoc)
    ds_khoi, ds_lien_ket = dao.lay_danh_sach_khoi_va_lien_ket(nam.ma_nam_hoc)
    return {'ma_nam_hoc': nam.ma_nam_hoc,
            'ds_nam_hoc': [{'ma_nam_hoc': n.ma_nam_hoc, 'ten_nam_hoc': n.ten_nam_hoc}
                           for n in dao.lay_danh_sach_nam_hoc()],
            'ds_mon': [_mon_dict(m) for m in dao.lay_danh_muc_mon_hoc()],
            'ds_khoi': [{'ma_khoi': k.ma_khoi, 'ten_khoi': k.ten_khoi} for k in ds_khoi],
            'ds_lien_ket': [_lien_ket_dict(k) for k in ds_lien_ket]}


@_chi_doc
def tim_kiem_mon(ma_admin, ma_nam_hoc, tu_khoa='', ma_khoi_tuy_chon=None):
    _kiem_tra_quyen(ma_admin)
    nam = _kiem_tra_nam_hoc(ma_nam_hoc)
    khoi = None
    if ma_khoi_tuy_chon not in (None, ''):
        khoi = _kiem_tra_khoi(ma_khoi_tuy_chon).ma_khoi
    keyword = _tu_khoa(tu_khoa)
    if len(' '.join(keyword.split())) > 100:
        raise AdminServiceError('Từ khóa môn học quá dài.')
    ds_mon = dao.tim_mon_theo_ten(keyword)
    ds_lien_ket = dao.lay_khoi_ap_dung_va_trang_thai(
        [m.ma_mon for m in ds_mon], nam.ma_nam_hoc, khoi,
        DANG_AP_DUNG if khoi is not None else None)
    theo_mon = {}
    for k in ds_lien_ket:
        theo_mon.setdefault(k.ma_mon, []).append(_lien_ket_dict(k))
    return [{**_mon_dict(m), 'ds_lien_ket': theo_mon.get(m.ma_mon, [])}
            for m in ds_mon if khoi is None or m.ma_mon in theo_mon]


def _kiem_tra_them(ma_nam_hoc, ma_khoi, ma_mon_chon, ten_moi):
    nam = _kiem_tra_nam_hoc(ma_nam_hoc, cho_phep_ghi=True)
    khoi = _kiem_tra_khoi(ma_khoi)
    mon = None
    if ma_mon_chon not in (None, ''):
        if ten_moi not in (None, ''):
            raise AdminServiceError('Chỉ chọn môn có sẵn hoặc nhập tên môn mới.')
        mon = _bat_buoc(dao.lay_mon(_ma(ma_mon_chon, 'Môn học')), 'môn học')
        ten = mon.ten_mon
    else:
        ten = _ten_mon(ten_moi)
        if dao.lay_mon_theo_ten(ten) is not None:
            raise AdminServiceError('Tên môn đã tồn tại. Hãy chọn môn có sẵn.',
                                    'DUPLICATE_NAME', 409)
    lien_ket = (dao.lay_lien_ket_va_trang_thai(mon.ma_mon, khoi.ma_khoi, nam.ma_nam_hoc)
                if mon else None)
    if lien_ket and lien_ket.trang_thai == DANG_AP_DUNG:
        raise AdminServiceError('Môn đã áp dụng cho khối và năm học này.',
                                'ALREADY_APPLIED', 409)
    return {'nghiep_vu': 'THEM_MON', 'ma_nam_hoc': nam.ma_nam_hoc,
            'ma_khoi': khoi.ma_khoi, 'ma_mon_chon': mon.ma_mon if mon else None,
            'ten_moi': None if mon else ten, 'ten_mon': ten,
            'hanh_dong': 'AP_DUNG_LAI' if lien_ket else ('THEM_LIEN_KET' if mon else 'TAO_MON'),
            'phien_ban_goc': {'mon': _mon_dict(mon) if mon else None,
                              'lien_ket': _lien_ket_dict(lien_ket) if lien_ket else None}}


@_chi_doc
def yeu_cau_them_mon(ma_admin, ma_nam_hoc, ma_khoi, ma_mon_chon=None, ten_moi=None):
    _kiem_tra_quyen(ma_admin)
    return _kiem_tra_them(ma_nam_hoc, ma_khoi, ma_mon_chon, ten_moi)


def xac_nhan_them_mon(ma_admin, du_lieu_da_chon, phien_ban_goc):
    if not isinstance(du_lieu_da_chon, dict):
        raise AdminServiceError('Dữ liệu xác nhận không hợp lệ.')
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        d = _kiem_tra_them(du_lieu_da_chon.get('ma_nam_hoc'), du_lieu_da_chon.get('ma_khoi'),
                          du_lieu_da_chon.get('ma_mon_chon'), du_lieu_da_chon.get('ten_moi'))
        if d != du_lieu_da_chon or d['phien_ban_goc'] != phien_ban_goc:
            _du_lieu_thay_doi()
        mon = dao.lay_mon(d['ma_mon_chon']) if d['ma_mon_chon'] else dao.them_mon(d['ten_mon'])
        lien_ket = dao.lay_lien_ket_va_trang_thai(mon.ma_mon, d['ma_khoi'], d['ma_nam_hoc'])
        if lien_ket is None:
            lien_ket = dao.them_lien_ket(mon.ma_mon, d['ma_khoi'], d['ma_nam_hoc'])
        else:
            lien_ket.ap_dung()
        db.session.flush()
        result = {'mon': _mon_dict(mon), 'lien_ket': _lien_ket_dict(lien_ket),
                  'message': 'Đã thêm hoặc áp dụng lại môn học.'}
    return result


def _kiem_tra_go(ma_mon, ma_khoi, ma_nam_hoc):
    nam = _kiem_tra_nam_hoc(ma_nam_hoc, cho_phep_ghi=True)
    khoi = _kiem_tra_khoi(ma_khoi)
    mon = _bat_buoc(dao.lay_mon(_ma(ma_mon, 'Môn học')), 'môn học')
    lk = _bat_buoc(dao.lay_lien_ket_va_trang_thai(mon.ma_mon, khoi.ma_khoi,
                                                nam.ma_nam_hoc), 'liên kết môn học')
    if lk.trang_thai != DANG_AP_DUNG:
        raise AdminServiceError('Môn đã ngừng áp dụng.', 'NOT_ACTIVE', 409)
    phu_thuoc = dao.kiem_tra_du_lieu_phu_thuoc(mon.ma_mon, khoi.ma_khoi, nam.ma_nam_hoc)
    if any(phu_thuoc.values()):
        raise AdminServiceError('Không thể gỡ môn vì đã có phân công hoặc bảng điểm liên quan.',
                                'DEPENDENCY_EXISTS', 409)
    return {'nghiep_vu': 'GO_MON', 'ma_mon': mon.ma_mon, 'ma_khoi': khoi.ma_khoi,
            'ma_nam_hoc': nam.ma_nam_hoc, 'ten_mon': mon.ten_mon,
            'phien_ban_goc': {'mon': _mon_dict(mon), 'lien_ket': _lien_ket_dict(lk)}}


@_chi_doc
def yeu_cau_go_mon(ma_admin, ma_mon, ma_khoi, ma_nam_hoc):
    _kiem_tra_quyen(ma_admin)
    return _kiem_tra_go(ma_mon, ma_khoi, ma_nam_hoc)


def xac_nhan_go(ma_admin, ma_mon, ma_khoi, ma_nam_hoc, phien_ban_goc):
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        d = _kiem_tra_go(ma_mon, ma_khoi, ma_nam_hoc)
        if d['phien_ban_goc'] != phien_ban_goc:
            _du_lieu_thay_doi()
        lk = dao.lay_lien_ket_va_trang_thai(d['ma_mon'], d['ma_khoi'], d['ma_nam_hoc'])
        lk.ngung_ap_dung()
        db.session.flush()
        result = {'lien_ket': _lien_ket_dict(lk), 'message': 'Đã ngừng áp dụng môn học.'}
    return result


def _kiem_tra_cap_nhat(ma_mon, ten_moi):
    mon = _bat_buoc(dao.lay_mon(_ma(ma_mon, 'Môn học')), 'môn học')
    ten_moi = _ten_mon(ten_moi)
    trung = dao.lay_mon_theo_ten(ten_moi)
    if trung and trung.ma_mon != mon.ma_mon:
        raise AdminServiceError('Tên môn học đã tồn tại.', 'DUPLICATE_NAME', 409)
    ds = [_lien_ket_dict(k) for k in dao.lay_khoi_ap_dung_va_trang_thai([mon.ma_mon])]
    return {'nghiep_vu': 'CAP_NHAT_MON', 'ma_mon': mon.ma_mon,
            'ten_cu': mon.ten_mon, 'ten_moi': ten_moi,
            'co_thay_doi': mon.ten_mon != ten_moi, 'ds_anh_huong': ds,
            'phien_ban_goc': {'mon': _mon_dict(mon), 'ds_anh_huong': ds, 'ten_moi': ten_moi}}


@_chi_doc
def yeu_cau_cap_nhat(ma_admin, ma_mon, ten_moi, phien_ban_goc=None):
    _kiem_tra_quyen(ma_admin)
    d = _kiem_tra_cap_nhat(ma_mon, ten_moi)
    if phien_ban_goc is not None and d['phien_ban_goc']['mon']['phien_ban'] != phien_ban_goc:
        _du_lieu_thay_doi()
    return d


def xac_nhan_cap_nhat(ma_admin, ma_mon, ten_moi, phien_ban_goc):
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        d = _kiem_tra_cap_nhat(ma_mon, ten_moi)
        if d['phien_ban_goc'] != phien_ban_goc:
            _du_lieu_thay_doi()
        mon = dao.lay_mon(d['ma_mon'])
        if d['co_thay_doi']:
            mon.cap_nhat_ten(d['ten_moi'])
            db.session.flush()
        result = {'mon': _mon_dict(mon), 'co_thay_doi': d['co_thay_doi'],
                  'message': 'Đã cập nhật tên môn.' if d['co_thay_doi'] else 'Tên môn không thay đổi.'}
    return result


def _chuoi(value, ten, max_length):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
        raise AdminServiceError(f'{ten} không hợp lệ (1–{max_length} ký tự).')
    return value.strip()


def _lay_vai_tro(ds_ten):
    if not isinstance(ds_ten, (list, tuple)) or not ds_ten or any(
            not isinstance(t, str) or t not in VAI_TRO for t in ds_ten):
        raise AdminServiceError('Chọn ít nhất một vai trò hợp lệ.')
    ds_ten = set(ds_ten)
    roles = dao.lay_vai_tro_theo_ten(ds_ten)
    if {v.ten_vai_tro for v in roles} != ds_ten:
        raise AdminServiceError('Danh mục vai trò chưa được thiết lập.', 'ROLE_NOT_SEEDED', 409)
    return roles


def _user_dict(u):
    return {'ma_nd': u.ma_nd, 'ten_dang_nhap': u.ten_dang_nhap,
            'ho_ten': u.ho_ten, 'trang_thai': u.trang_thai,
            'vai_tros': sorted(v.ten_vai_tro for v in u.vai_tros)}


@_chi_doc
def lay_danh_sach_tai_khoan(ma_admin, tu_khoa=None, vai_tro=None):
    _kiem_tra_quyen(ma_admin)
    if vai_tro not in (None, '') and vai_tro not in VAI_TRO:
        raise AdminServiceError('Vai trò không hợp lệ.')
    return [_user_dict(u) for u in dao.lay_danh_sach_nguoi_dung(_tu_khoa(tu_khoa), vai_tro)]


@_chi_doc
def lay_danh_sach_vai_tro(ma_admin):
    _kiem_tra_quyen(ma_admin)
    return [{'ma_vai_tro': v.ma_vai_tro, 'ten_vai_tro': v.ten_vai_tro}
            for v in dao.lay_danh_sach_vai_tro()]


def tao_tai_khoan(ma_admin, ten_dang_nhap, mat_khau, ho_ten, ds_vai_tro):
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        ten = _chuoi(ten_dang_nhap, 'Tên đăng nhập', 50)
        ho_ten = _chuoi(ho_ten, 'Họ tên', 100)
        if not isinstance(mat_khau, str) or not mat_khau.strip() or len(mat_khau) > 256:
            raise AdminServiceError('Mật khẩu không được để trống hoặc dài quá 256 ký tự.')
        if dao.lay_nguoi_dung_theo_ten(ten):
            raise AdminServiceError('Tên đăng nhập đã tồn tại.', 'DUPLICATE_USERNAME', 409)
        u = NguoiDung(ten_dang_nhap=ten, ho_ten=ho_ten, trang_thai=HOAT_DONG)
        u.vai_tros = _lay_vai_tro(ds_vai_tro)
        u.set_password(mat_khau)
        dao.them_nguoi_dung(u)
        result = _user_dict(u)
    return result


def _bao_ve_admin_cuoi(u, giu_admin):
    if u.is_active and u.has_role('ADMIN') and not giu_admin and dao.dem_admin_hoat_dong() <= 1:
        raise AdminServiceError('Không được vô hiệu hóa quản trị viên hoạt động cuối cùng.',
                                'LAST_ADMIN', 409)


def phan_quyen_tai_khoan(ma_admin, ma_nd, ds_vai_tro):
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        u = _bat_buoc(dao.lay_nguoi_dung(_ma(ma_nd, 'Tài khoản')), 'tài khoản')
        roles = _lay_vai_tro(ds_vai_tro)
        _bao_ve_admin_cuoi(u, any(v.ten_vai_tro == 'ADMIN' for v in roles))
        u.vai_tros = roles
        db.session.flush()
        result = _user_dict(u)
    return result


def cap_nhat_trang_thai_tai_khoan(ma_admin, ma_nd, trang_thai):
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        u = _bat_buoc(dao.lay_nguoi_dung(_ma(ma_nd, 'Tài khoản')), 'tài khoản')
        if trang_thai not in [t.value for t in TrangThaiTaiKhoan]:
            raise AdminServiceError('Trạng thái tài khoản không hợp lệ.')
        _bao_ve_admin_cuoi(u, trang_thai == HOAT_DONG)
        u.trang_thai = trang_thai
        db.session.flush()
        result = _user_dict(u)
    return result


@_chi_doc
def lay_tai_khoan(ma_admin, ma_nd):
    _kiem_tra_quyen(ma_admin)
    user = _bat_buoc(dao.lay_nguoi_dung(_ma(ma_nd, 'Tài khoản')), 'tài khoản')
    return _user_dict(user)


def dat_lai_mat_khau(ma_admin, ma_nd, mat_khau_admin, mat_khau_moi, xac_nhan_mat_khau):
    with _giao_dich():
        admin = _kiem_tra_quyen(ma_admin)
        user = _bat_buoc(dao.lay_nguoi_dung(_ma(ma_nd, 'Tài khoản')), 'tài khoản')
        if not isinstance(mat_khau_admin, str) or len(mat_khau_admin) > 256 or not admin.check_password(mat_khau_admin):
            raise AdminServiceError('Mật khẩu quản trị viên không chính xác.', 'INVALID_PASSWORD', 400)
        if not isinstance(mat_khau_moi, str) or not mat_khau_moi.strip() or not 8 <= len(mat_khau_moi) <= 256:
            raise AdminServiceError('Mật khẩu mới phải có từ 8 đến 256 ký tự.')
        if mat_khau_moi != xac_nhan_mat_khau:
            raise AdminServiceError('Xác nhận mật khẩu không khớp.')
        if user.check_password(mat_khau_moi):
            raise AdminServiceError('Mật khẩu mới phải khác mật khẩu hiện tại.')
        user.set_password(mat_khau_moi)
        db.session.flush()


@_chi_doc
def lay_danh_sach_phan_cong(ma_admin, ma_nam_hoc=None):
    _kiem_tra_quyen(ma_admin)
    if ma_nam_hoc is not None:
        ma_nam_hoc = _kiem_tra_nam_hoc(ma_nam_hoc).ma_nam_hoc
    return [{'ma_phan_cong': p.ma_phan_cong, 'ma_nd': p.ma_nd,
             'ma_lop': p.ma_lop, 'ma_mon': p.ma_mon, 'ma_hk': p.ma_hk}
            for p in dao.lay_danh_sach_phan_cong(ma_nam_hoc)]


def phan_cong_giang_day(ma_admin, ma_giao_vien, ma_lop, ma_mon, ma_hk):
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        gv = _bat_buoc(dao.lay_nguoi_dung(_ma(ma_giao_vien, 'Giáo viên')), 'giáo viên')
        if not gv.is_active or not gv.has_role('GIAO_VIEN'):
            raise AdminServiceError('Tài khoản không phải giáo viên đang hoạt động.')
        lop = _bat_buoc(dao.lay_lop(_ma(ma_lop, 'Lớp')), 'lớp')
        mon = _bat_buoc(dao.lay_mon(_ma(ma_mon, 'Môn học')), 'môn học')
        hk = _bat_buoc(dao.lay_hoc_ky(_ma(ma_hk, 'Học kỳ')), 'học kỳ')
        _kiem_tra_nam_hoc(lop.ma_nam_hoc, cho_phep_ghi=True)
        if hk.ma_nam_hoc != lop.ma_nam_hoc:
            raise AdminServiceError('Học kỳ và lớp phải cùng năm học.')
        lk = dao.lay_lien_ket_va_trang_thai(mon.ma_mon, lop.ma_khoi, lop.ma_nam_hoc)
        if lk is None or lk.trang_thai != DANG_AP_DUNG:
            raise AdminServiceError('Môn chưa áp dụng cho khối và năm học của lớp.')
        pc = dao.lay_phan_cong(lop.ma_lop, mon.ma_mon, hk.ma_hk)
        if pc and pc.ma_nd != gv.ma_nd:
            raise AdminServiceError('Lớp–môn–học kỳ đã có giáo viên khác.',
                                    'ASSIGNMENT_CONFLICT', 409)
        if pc is None:
            pc = dao.them_phan_cong(gv.ma_nd, lop.ma_lop, mon.ma_mon, hk.ma_hk, lk.ma_ap_dung)
        bd = dao.lay_bang_diem(pc.ma_phan_cong, hk.ma_hk)
        if bd is not None:
            raise AdminServiceError('Phân công và bảng điểm học kỳ đã tồn tại.', 'DUPLICATE_ASSIGNMENT', 409)
        bd = dao.tao_bang_diem_mac_dinh(pc.ma_phan_cong, hk.ma_hk)
        db.session.flush()
        result = {'ma_phan_cong': pc.ma_phan_cong, 'ma_bang_diem': bd.ma_bang_diem,
                  'ma_hk': hk.ma_hk, 'message': 'Đã phân công và tạo bảng điểm mặc định.'}
    return result


@_chi_doc
def lay_quy_dinh(ma_admin):
    _kiem_tra_quyen(ma_admin)
    try:
        return {k.lower(): v for k,v in current_rules().items()}
    except CommonError as error:
        raise AdminServiceError(str(error)) from error


def cap_nhat_quy_dinh(ma_admin, tuoi_toi_thieu, tuoi_toi_da, si_so_toi_da):
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        try:
            values=update_rules({'TUOI_TOI_THIEU':tuoi_toi_thieu,'TUOI_TOI_DA':tuoi_toi_da,'SI_SO_TOI_DA':si_so_toi_da},ma_admin)
        except CommonError as error:
            raise AdminServiceError(str(error)) from error
    return values


@_chi_doc
def lay_danh_sach_nam_hoc(ma_admin):
    _kiem_tra_quyen(ma_admin)
    return [{'ma_nam_hoc': n.ma_nam_hoc, 'ten_nam_hoc': n.ten_nam_hoc}
            for n in dao.lay_danh_sach_nam_hoc()]


@_chi_doc
def lay_danh_muc_phan_cong(ma_admin):
    _kiem_tra_quyen(ma_admin)
    accounts = lay_danh_sach_tai_khoan(ma_admin)
    return {
        'ds_nam_hoc': lay_danh_sach_nam_hoc(ma_admin),
        'ds_nam_hoc_ghi': [n.ma_nam_hoc for n in dao.lay_danh_sach_nam_hoc()
                          if n.ngay_bat_dau and n.ngay_ket_thuc
                          and n.ngay_bat_dau <= n.ngay_ket_thuc
                          and n.ngay_ket_thuc >= date.today()],
        'ds_khoi': [{'ma_khoi': k.ma_khoi, 'ten_khoi': k.ten_khoi}
                    for k in dao.lay_danh_sach_khoi()],
        'ds_lien_ket': [{'ma_mon': k.ma_mon, 'ma_khoi': k.ma_khoi,
                         'ma_nam_hoc': k.ma_nam_hoc}
                        for k in dao.lay_khoi_ap_dung_va_trang_thai(trang_thai=DANG_AP_DUNG)],
        'ds_lop': [{'ma_lop': l.ma_lop, 'ten_lop': l.ten_lop,
                    'ma_nam_hoc': l.ma_nam_hoc, 'ma_khoi': l.ma_khoi}
                   for l in dao.lay_danh_sach_lop()],
        'ds_hoc_ky': [{'ma_hk': h.ma_hk, 'ten_hk': h.ten_hk,
                       'ma_nam_hoc': h.ma_nam_hoc}
                      for h in dao.lay_danh_sach_hoc_ky()],
        'ds_mon': [_mon_dict(m) for m in dao.lay_danh_muc_mon_hoc()],
        'ds_tai_khoan': accounts,
        'ds_giao_vien': [u for u in accounts if u['trang_thai'] == HOAT_DONG
                         and 'GIAO_VIEN' in u['vai_tros']],
    }


@_chi_doc
def lay_thiet_lap_nam_hoc(ma_admin):
    _kiem_tra_quyen(ma_admin)
    from app.dao import common_dao as common
    return [{'year':n,'semesters':common.get_semesters(n.ma_nam_hoc)} for n in common.get_years()]


def thiet_lap_nam_hoc(ma_admin, form):
    from app.models import NamHoc, HocKy, KhoiLop, Lop
    from app.dao import common_dao as common
    with _giao_dich():
        _kiem_tra_quyen(ma_admin)
        name=_chuoi(form.get('ten_nam_hoc'),'Tên năm học',20)
        try:
            start,end,h1s,h1e,h2s,h2e=[_ngay(form.get(k)) for k in ('ngay_bat_dau','ngay_ket_thuc','hk1_bat_dau','hk1_ket_thuc','hk2_bat_dau','hk2_ket_thuc')]
        except (ValueError,TypeError): raise AdminServiceError('Vui lòng nhập đủ các ngày hợp lệ.')
        if not start<=h1s<=h1e<h2s<=h2e<=end: raise AdminServiceError('Hai học kỳ phải nối tiếp và nằm trong năm học.')
        years=common.get_years(); y=next((n for n in years if n.ten_nam_hoc==name),None)
        if any(n is not y and n.ngay_bat_dau and n.ngay_ket_thuc and start<=n.ngay_ket_thuc and end>=n.ngay_bat_dau for n in years): raise AdminServiceError('Khoảng thời gian trùng năm học khác.')
        if y is None:
            y=NamHoc(ten_nam_hoc=name,ngay_bat_dau=start,ngay_ket_thuc=end); common.add(y); common.flush()
        else:
            if (y.ngay_bat_dau and y.ngay_bat_dau!=start) or (y.ngay_ket_thuc and y.ngay_ket_thuc!=end): raise AdminServiceError('Năm học đã có mốc khác; cần đối chiếu dữ liệu trước khi sửa.')
            y.ngay_bat_dau=start; y.ngay_ket_thuc=end
        sems={h.ten_hk:h for h in common.get_semesters(y.ma_nam_hoc)}
        for label,a,b in [('HK1',h1s,h1e),('HK2',h2s,h2e)]:
            h=sems.get(label)
            if h:
                if (h.ngay_bat_dau and h.ngay_bat_dau!=a) or (h.ngay_ket_thuc and h.ngay_ket_thuc!=b): raise AdminServiceError('Học kỳ đã có mốc khác; cần đối chiếu trước khi sửa.')
                h.ngay_bat_dau=a; h.ngay_ket_thuc=b
            else: common.add(HocKy(ma_nam_hoc=y.ma_nam_hoc,ten_hk=label,ngay_bat_dau=a,ngay_ket_thuc=b))
        grades={g.ten_khoi:g for g in common.get_grades()}; existing={l.ma_khoi for l in common.get_classes(y.ma_nam_hoc)}
        for label in ('10','11','12'):
            g=grades.get(label)
            if g is None: g=KhoiLop(ten_khoi=label); common.add(g); common.flush()
            if g.ma_khoi not in existing:
                if end<date.today(): continue
                common.add(Lop(ten_lop=label+'A1',ma_khoi=g.ma_khoi,ma_nam_hoc=y.ma_nam_hoc))
    return y.ma_nam_hoc
