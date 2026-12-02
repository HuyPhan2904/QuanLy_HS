"""Kiem thu HTTP voi Flask test client, khong mo database cua nhom.

Service duoc thay bang mock de kiem tra dung hop dong va quyen/CSRF.
"""
import importlib.util
from pathlib import Path
import re

import pytest
from flask import Flask
from flask_login import LoginManager, UserMixin
from flask_wtf.csrf import CSRFProtect

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'admin_controller_under_test', ROOT / 'app/controllers/admin_controller.py')
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)


class Account(UserMixin):
    def __init__(self, ma_nd, role, active=True):
        self.ma_nd = ma_nd
        self.ho_ten = 'Tài khoản kiểm thử'
        self.vai_tro = role
        self.active = active

    def get_id(self):
        return str(self.ma_nd)

    @property
    def is_active(self):
        return self.active

    def has_role(self, role):
        return role == self.vai_tro


@pytest.fixture
def context(monkeypatch):
    app = Flask(__name__, template_folder=str(ROOT / 'app/templates'))
    app.config.update(TESTING=True, SECRET_KEY='test-only', WTF_CSRF_ENABLED=True)
    login = LoginManager(app)
    CSRFProtect(app)
    users = {1: Account(1, 'ADMIN'), 2: Account(2, 'GIAO_VIEN'),
             3: Account(3, 'ADMIN'), 4: Account(4, 'ADMIN', False)}
    login.user_loader(lambda uid: users.get(int(uid)))
    calls = []
    years = [{'ma_nam_hoc': 1, 'ten_nam_hoc': '2026–2027'}]
    preview = {'nghiep_vu': 'THEM_MON', 'ma_nam_hoc': 1, 'ma_khoi': 10,
               'ma_mon_chon': None, 'ten_moi': 'Toán', 'ten_mon': 'Toán',
               'hanh_dong': 'TAO_MON', 'phien_ban_goc': {'mon': None, 'lien_ket': None}}
    def call(name, *args, **kwargs):
        calls.append((name, args, kwargs))
        if name == 'lay_danh_sach_nam_hoc':
            return years
        if name == 'tai_danh_muc_va_pham_vi':
            return {'ma_nam_hoc': 1, 'ds_nam_hoc': years,
                    'ds_khoi': [{'ma_khoi': 10, 'ten_khoi': '10'}],
                    'ds_mon': [], 'ds_lien_ket': []}
        if name == 'tim_kiem_mon':
            return []
        if name == 'yeu_cau_them_mon':
            return preview
        if name == 'xac_nhan_them_mon':
            return {'message': 'Đã thêm môn.'}
        raise AssertionError(name)
    monkeypatch.setattr(controller, '_models_ready', lambda: True)
    monkeypatch.setattr(controller, '_call', call)
    app.register_blueprint(controller.admin_bp)
    return app.test_client(), calls, preview


def sign_in(client, uid=1):
    with client.session_transaction() as session:
        session['_user_id'] = str(uid)
        session['_fresh'] = True


def hidden(response, name):
    match = re.search(rb'name="' + name.encode() + rb'" value="([^"]+)"', response.data)
    assert match, response.data.decode()[:1000]
    return match.group(1).decode()


def preview_page(client):
    response = client.get('/admin/subjects?ma_nam_hoc=1')
    csrf = hidden(response, 'csrf_token')
    response = client.post('/admin/subjects/preview/add', data={
        'csrf_token': csrf, 'ma_nam_hoc': '1', 'ma_khoi': '10', 'ten_moi': 'Toán'})
    assert response.status_code == 200
    return csrf, hidden(response, 'preview_token')


def test_anonymous_and_non_admin(context):
    client, calls, _ = context
    assert client.get('/admin/').status_code == 401
    sign_in(client, 2)
    assert client.get('/admin/subjects').status_code == 403
    sign_in(client, 4)
    assert client.get('/admin/').status_code == 403
    assert not calls


def test_confirm_uses_signed_snapshot_and_rejects_replay(context):
    client, calls, preview = context
    sign_in(client)
    csrf, token = preview_page(client)
    assert not any(c[0].startswith('xac_nhan') for c in calls)
    response = client.post('/admin/subjects/confirm', data={
        'csrf_token': csrf, 'preview_token': token, 'ma_mon': '999', 'ma_admin': '3'})
    assert response.status_code == 302
    assert calls[-1] == ('xac_nhan_them_mon', (preview, preview['phien_ban_goc']), {})
    assert client.post('/admin/subjects/confirm', data={
        'csrf_token': csrf, 'preview_token': token}).status_code == 409
    assert sum(c[0] == 'xac_nhan_them_mon' for c in calls) == 1


def test_cancel_tamper_and_other_account(context):
    client, calls, _ = context
    sign_in(client)
    csrf, token = preview_page(client)
    assert client.post('/admin/subjects/confirm', data={
        'csrf_token': csrf, 'preview_token': token + 'x'}).status_code == 409
    sign_in(client, 3)
    assert client.post('/admin/subjects/confirm', data={
        'csrf_token': csrf, 'preview_token': token}).status_code == 409
    sign_in(client)
    assert client.post('/admin/subjects/cancel', data={
        'csrf_token': csrf, 'preview_token': token}).status_code == 302
    assert client.post('/admin/subjects/confirm', data={
        'csrf_token': csrf, 'preview_token': token}).status_code == 409
    assert not any(c[0].startswith('xac_nhan') for c in calls)


def test_csrf_and_invalid_year(context):
    client, calls, _ = context
    sign_in(client)
    assert client.post('/admin/subjects/preview/add', data={}).status_code == 400
    page = client.get('/admin/subjects?ma_nam_hoc=1')
    csrf = hidden(page, 'csrf_token')
    before = len(calls)
    assert client.post('/admin/subjects/preview/add', data={
        'csrf_token': csrf, 'ma_nam_hoc': 'abc'}).status_code == 400
    assert len(calls) == before


def test_stale_service_error(context, monkeypatch):
    client, calls, _ = context
    sign_in(client)
    csrf, token = preview_page(client)
    def reject(*args, **kwargs):
        raise controller.AdminPageError('Dữ liệu đã thay đổi.', 409, 'STALE_DATA')
    monkeypatch.setattr(controller, '_call', reject)
    response = client.post('/admin/subjects/confirm', data={
        'csrf_token': csrf, 'preview_token': token})
    assert response.status_code == 409
    assert 'Dữ liệu đã thay đổi.'.encode() in response.data
    assert response.headers['Cache-Control'] == 'no-store'
