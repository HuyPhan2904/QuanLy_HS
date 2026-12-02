"""Controller quan tri: UC09, UC10, UC14, UC15, UC16.

UC08/UC17 su dung reports_bp cua nguoi 2. Controller khong truy van DB,
khong commit va khong thay the cac kiem tra trong admin_service.
"""

from hashlib import sha256
from hmac import compare_digest

from flask import (Blueprint, abort, current_app, flash, redirect,
                   render_template, request, session, url_for)
from flask_login import current_user, login_required
from itsdangerous import BadData, URLSafeTimedSerializer
from jinja2 import TemplateNotFound
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException


admin_bp = Blueprint('admin', __name__, url_prefix='/admin')
PREVIEW_MAX_AGE = 600
PREVIEW_SESSION_KEY = 'admin_preview_digest'
PREVIEW_SALT = 'quanly-hs-admin-uc10-v1'
BASE_ENDPOINTS = ('main.home', 'students.index', 'classes.index',
                  'allocation.index', 'placements.move', 'academics.rules')
ROLE_LABELS = {'ADMIN': 'Quản trị viên', 'GIAO_VIEN': 'Giáo viên',
               'GIAO_VU': 'Nhân viên nhà trường'}
STATUS_LABELS = {'HOAT_DONG': 'Hoạt động', 'TAM_KHOA': 'Tạm khóa',
                 'DA_KHOA': 'Đã khóa'}


class AdminPageError(Exception):
    """Loi an toan de hien thi, khong chua thong tin DB noi bo."""

    def __init__(self, message, status=400, code='INVALID_REQUEST'):
        super().__init__(message)
        self.status = status
        self.code = code


def _models_ready():
    # main dang co model cu va model moi trung ten bang. Chi kiem tra
    # contract da dang ky, khong import model moi de tranh trung metadata.
    from app import models
    return (hasattr(models.MonHoc, 'ten_mon_chuan')
            and hasattr(models.KhoiMonHoc, 'ma_nam_hoc')
            and hasattr(models.KhoiMonHoc, 'phien_ban')
            and hasattr(models.NguoiDung, 'has_role')
            and hasattr(models.NguoiDung, 'trang_thai'))


@admin_bp.before_request
@login_required
def require_admin():
    # Kiem tra co ban o Controller; Service doc lai quyen khi xu ly.
    has_role = getattr(current_user, 'has_role', None)
    is_admin = (has_role('ADMIN') if callable(has_role)
                else getattr(current_user, 'vai_tro', None) == 'ADMIN')
    if not current_user.is_active or not is_admin:
        abort(403)


def _call(name, *args, **kwargs):
    # Nap Service sau khi model chinh thuc da duoc nhom dong bo.
    if not _models_ready():
        raise AdminPageError('Model môn học và tài khoản chưa được đồng bộ. '
                             'Hãy liên hệ người phụ trách database.', 503,
                             'MODELS_NOT_READY')
    from app.services import admin_service
    try:
        return getattr(admin_service, name)(current_user.ma_nd, *args, **kwargs)
    except admin_service.AdminServiceError as error:
        raise AdminPageError(str(error), error.status, error.code) from error


def _page(template, **context):
    return render_template('admin/' + template, **context)


@admin_bp.context_processor
def admin_context():
    # base.html tren main co mot so url_for den Blueprint chua co route.
    # Dung base chung ngay khi cac endpoint do da san sang, khong sua file cua nguoi 1.
    endpoints = current_app.view_functions
    shell = 'admin/_shell.html'
    if all(endpoint in endpoints for endpoint in BASE_ENDPOINTS):
        try:
            current_app.jinja_env.get_template('base.html')
            shell = 'base.html'
        except TemplateNotFound:
            pass
    return {'admin_shell': shell, 'role_labels': ROLE_LABELS,
            'status_labels': STATUS_LABELS,
            'reports_available': 'reports.index' in endpoints,
            'logout_available': 'auth.logout' in endpoints,
            'home_available': 'main.home' in endpoints}


@admin_bp.errorhandler(AdminPageError)
def handle_admin_error(error):
    return _page('error.html', page_title='Không thể thực hiện',
                 message=str(error), code=error.code), error.status


@admin_bp.errorhandler(SQLAlchemyError)
def handle_database_error(error):
    # Khong hien thi SQL, tham so hay traceback cho nguoi dung.
    current_app.logger.error('Admin database error: %s', type(error).__name__)
    return _page('error.html', page_title='Không thể thực hiện',
                 message='Không thể đọc hoặc lưu dữ liệu. Hãy kiểm tra trạng thái trước khi thử lại.',
                 code='DATABASE_ERROR'), 503


@admin_bp.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error
    current_app.logger.error('Admin request error: %s', type(error).__name__)
    return _page('error.html', page_title='Không thể thực hiện',
                 message='Đã xảy ra lỗi nội bộ. Hãy kiểm tra dữ liệu trước khi thử lại.',
                 code='INTERNAL_ERROR'), 500


def _positive_int(value, label):
    # Chi kiem tra dinh dang request; Service van kiem tra du lieu/nghiep vu.
    if (not isinstance(value, str) or not value.isascii() or not value.isdigit()
            or len(value) > 10):
        raise AdminPageError(f'{label} không hợp lệ.')
    number = int(value)
    if not 1 <= number <= 2147483647:
        raise AdminPageError(f'{label} không hợp lệ.')
    return number


def _serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt=PREVIEW_SALT)


def _digest(token):
    return sha256(token.encode('utf-8')).hexdigest()


def _issue_preview(preview, ma_nam_hoc):
    # Snapshot do Service tao, ky gan voi tai khoan. Session chi giu digest,
    # khong dua toan bo danh sach anh huong vao cookie.
    token = _serializer().dumps({'ma_admin': current_user.ma_nd,
                                 'ma_nam_hoc': ma_nam_hoc, 'preview': preview})
    session[PREVIEW_SESSION_KEY] = _digest(token)
    return token


def _read_preview(token):
    expected = session.get(PREVIEW_SESSION_KEY, '')
    if (not isinstance(token, str) or not token or len(token) > 1000000
            or not isinstance(expected, str)
            or not compare_digest(expected, _digest(token))):
        raise AdminPageError('Bản xem trước không còn hợp lệ. Hãy tạo lại.', 409,
                             'INVALID_PREVIEW')
    try:
        data = _serializer().loads(token, max_age=PREVIEW_MAX_AGE)
    except BadData as error:
        raise AdminPageError('Bản xem trước đã hết hạn hoặc không hợp lệ.', 409,
                             'INVALID_PREVIEW') from error
    if (not isinstance(data, dict) or data.get('ma_admin') != current_user.ma_nd
            or not isinstance(data.get('preview'), dict)):
        raise AdminPageError('Bản xem trước không thuộc tài khoản hiện tại.', 409,
                             'INVALID_PREVIEW')
    return data


@admin_bp.get('/')
def index():
    return _page('index.html', page_title='Quản trị hệ thống',
                 models_ready=_models_ready())


# UC10 - Danh muc, tim kiem va xem truoc/xac nhan.
@admin_bp.get('/subjects')
def subjects():
    years = _call('lay_danh_sach_nam_hoc')
    year = request.args.get('ma_nam_hoc', '')
    keyword = request.args.get('tu_khoa', '')
    grade = request.args.get('ma_khoi', '')
    catalog, rows = None, []
    if year:
        catalog = _call('tai_danh_muc_va_pham_vi', year)
        rows = _call('tim_kiem_mon', year, keyword, grade or None)
    return _page('subjects.html', page_title='Quản lý môn học', years=years,
                 year=year, keyword=keyword, grade=grade, catalog=catalog, rows=rows)


@admin_bp.post('/subjects/preview/<action>')
def subject_preview(action):
    form = request.form
    year = _positive_int(form.get('ma_nam_hoc'), 'Năm học')
    if action == 'add':
        preview = _call('yeu_cau_them_mon', year, form.get('ma_khoi'),
                        form.get('ma_mon_chon') or None, form.get('ten_moi') or None)
    elif action == 'remove':
        preview = _call('yeu_cau_go_mon', form.get('ma_mon'), form.get('ma_khoi'), year)
    elif action == 'rename':
        preview = _call('yeu_cau_cap_nhat', form.get('ma_mon'), form.get('ten_moi'),
                        _positive_int(form.get('phien_ban'), 'Phiên bản môn'))
    else:
        abort(404)
    # Lay ten nam hoc/khoi de hien thi; khong thay doi snapshot cua Service.
    catalog = _call('tai_danh_muc_va_pham_vi', year)
    if action == 'rename' and not preview['co_thay_doi']:
        flash('Tên môn không thay đổi.', 'info')
        return redirect(url_for('admin.subjects', ma_nam_hoc=year))
    token = _issue_preview(preview, year)
    return _page('subject_preview.html', page_title='Xác nhận thao tác môn học',
                 preview=preview, token=token, year=year, catalog=catalog)


@admin_bp.post('/subjects/confirm')
def subject_confirm():
    data = _read_preview(request.form.get('preview_token', ''))
    # Chi su dung snapshot da ky, khong nhan ID/phien ban moi tu form.
    preview = data['preview']
    version = preview['phien_ban_goc']
    session.pop(PREVIEW_SESSION_KEY, None)
    action = preview['nghiep_vu']
    if action == 'THEM_MON':
        result = _call('xac_nhan_them_mon', preview, version)
    elif action == 'GO_MON':
        result = _call('xac_nhan_go', preview['ma_mon'], preview['ma_khoi'],
                       preview['ma_nam_hoc'], version)
    elif action == 'CAP_NHAT_MON':
        result = _call('xac_nhan_cap_nhat', preview['ma_mon'], preview['ten_moi'], version)
    else:
        abort(400)
    flash(result['message'], 'success')
    return redirect(url_for('admin.subjects', ma_nam_hoc=data['ma_nam_hoc']))


@admin_bp.post('/subjects/cancel')
def subject_cancel():
    data = _read_preview(request.form.get('preview_token', ''))
    session.pop(PREVIEW_SESSION_KEY, None)
    flash('Đã hủy thao tác, không thay đổi dữ liệu.', 'info')
    return redirect(url_for('admin.subjects', ma_nam_hoc=data['ma_nam_hoc']))


# UC14, UC15 - Chi hien thi vai tro da ton tai, khong seed vai tro moi.
@admin_bp.get('/users')
def users():
    keyword = request.args.get('tu_khoa', '')
    role = request.args.get('vai_tro', '')
    rows = _call('lay_danh_sach_tai_khoan', keyword, role or None)
    roles = _call('lay_danh_sach_vai_tro')
    return _page('users.html', page_title='Quản lý tài khoản', rows=rows,
                 roles=roles, keyword=keyword, role=role)


@admin_bp.post('/users/create')
def user_create():
    form = request.form
    _call('tao_tai_khoan', form.get('ten_dang_nhap'), form.get('mat_khau'),
          form.get('ho_ten'), form.getlist('ds_vai_tro'))
    flash('Đã tạo tài khoản.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.post('/users/<int:ma_nd>/roles')
def user_roles(ma_nd):
    _call('phan_quyen_tai_khoan', ma_nd, request.form.getlist('ds_vai_tro'))
    flash('Đã cập nhật vai trò.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.post('/users/<int:ma_nd>/status')
def user_status(ma_nd):
    _call('cap_nhat_trang_thai_tai_khoan', ma_nd, request.form.get('trang_thai'))
    flash('Đã cập nhật trạng thái tài khoản.', 'success')
    return redirect(url_for('admin.users'))


# UC16 - Lua chon danh muc tu Service, khong truy van trong Controller.
@admin_bp.get('/assignments')
def assignments():
    options = _call('lay_danh_muc_phan_cong')
    year = request.args.get('ma_nam_hoc', '')
    rows = _call('lay_danh_sach_phan_cong', year or None)
    year_names = {y['ma_nam_hoc']: y['ten_nam_hoc'] for y in options['ds_nam_hoc']}
    return _page('assignments.html', page_title='Phân công giảng dạy',
                 options=options, rows=rows, year=year, year_names=year_names,
                 account_names={u['ma_nd']: u['ho_ten'] for u in options['ds_tai_khoan']},
                 class_names={l['ma_lop']: l['ten_lop'] for l in options['ds_lop']},
                 class_years={l['ma_lop']: year_names.get(l['ma_nam_hoc'], '—')
                              for l in options['ds_lop']},
                 subject_names={m['ma_mon']: m['ten_mon'] for m in options['ds_mon']})


@admin_bp.post('/assignments/create')
def assignment_create():
    form = request.form
    result = _call('phan_cong_giang_day', form.get('ma_giao_vien'),
                   form.get('ma_lop'), form.get('ma_mon'), form.get('ma_hk'))
    flash(result['message'], 'success')
    return redirect(url_for('admin.assignments'))


# UC09 - Service mac dinh chan cap nhat key-value thieu lich su hieu luc.
@admin_bp.get('/rules')
def rules():
    values = _call('lay_quy_dinh')
    return _page('rules.html', page_title='Thay đổi quy định', values=values,
                 allow_update=current_app.config.get('ADMIN_ALLOW_LEGACY_RULE_UPDATE') is True)


@admin_bp.post('/rules')
def rules_update():
    form = request.form
    _call('cap_nhat_quy_dinh', form.get('tuoi_toi_thieu'), form.get('tuoi_toi_da'),
          form.get('si_so_toi_da'))
    flash('Đã cập nhật quy định.', 'success')
    return redirect(url_for('admin.rules'))


@admin_bp.after_request
def prevent_admin_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    return response
