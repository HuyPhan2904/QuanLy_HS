"""Kiem tra Jinja2 voi du lieu dai dien, khong can database."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
YEARS = [{'ma_nam_hoc': 1, 'ten_nam_hoc': '2026–2027'}]
LINK = {'ma_ap_dung': 1, 'ma_mon': 1, 'ma_khoi': 10, 'ten_khoi': '10',
        'ma_nam_hoc': 1, 'ten_nam_hoc': '2026–2027', 'trang_thai': 'DANG_AP_DUNG',
        'phien_ban': 1}
MON = {'ma_mon': 1, 'ten_mon': '<script>Toán</script>', 'phien_ban': 1}
CATALOG = {'ma_nam_hoc': 1, 'ds_nam_hoc': YEARS, 'ds_mon': [MON],
           'ds_khoi': [{'ma_khoi': 10, 'ten_khoi': '10'}], 'ds_lien_ket': [LINK]}
ACCOUNT = {'ma_nd': 2, 'ho_ten': 'Giáo viên A', 'ten_dang_nhap': 'gv',
           'trang_thai': 'HOAT_DONG', 'vai_tros': ['GIAO_VIEN']}


@pytest.fixture
def env():
    jinja = Environment(loader=FileSystemLoader(ROOT / 'app/templates'),
                        undefined=StrictUndefined, autoescape=select_autoescape())
    jinja.globals.update(url_for=lambda endpoint, **kw: '/' + endpoint,
                         csrf_token=lambda: 'csrf-test',
                         get_flashed_messages=lambda **kw: [])
    return jinja


def render(env, page, **context):
    return env.get_template('admin/' + page + '.html').render(
        page_title='Kiểm thử',
        request=SimpleNamespace(endpoint='admin.' + page),
        current_user=SimpleNamespace(ho_ten='Quản trị viên', is_authenticated=True, is_active=True, has_role=lambda role: role=='ADMIN'),
        reports_available=True, home_available=True, logout_available=True,
        role_labels={'GIAO_VIEN': 'Giáo viên'}, status_labels={'HOAT_DONG': 'Hoạt động'},
        **context)


def test_index(env):
    assert 'Trang quản trị' in render(env, 'index') and 'admin.subjects' in render(env, 'index')


@pytest.mark.parametrize('catalog', [None, CATALOG])
def test_subjects(env, catalog):
    rows = [{**MON, 'ds_lien_ket': [LINK]}] if catalog else []
    html = render(env, 'subjects', years=YEARS, year='1', keyword='', grade='',
                  catalog=catalog, rows=rows)
    assert '<script>Toán</script>' not in html
    if catalog:
        assert '&lt;script&gt;Toán&lt;/script&gt;' in html
        assert 'csrf-test' in html
        assert 'Gỡ khỏi khối' in html


@pytest.mark.parametrize('preview', [
    {'nghiep_vu': 'THEM_MON', 'hanh_dong': 'TAO_MON', 'ten_mon': 'Toán', 'ma_nam_hoc': 1, 'ma_khoi': 10},
    {'nghiep_vu': 'THEM_MON', 'hanh_dong': 'AP_DUNG_LAI', 'ten_mon': 'Toán', 'ma_nam_hoc': 1, 'ma_khoi': 10},
    {'nghiep_vu': 'GO_MON', 'ten_mon': 'Toán', 'phien_ban_goc': {'lien_ket': LINK}},
    {'nghiep_vu': 'CAP_NHAT_MON', 'ten_cu': 'Toán', 'ten_moi': 'Đại số', 'ds_anh_huong': [LINK]},
])
def test_preview(env, preview):
    html = render(env, 'subject_preview', preview=preview, token='signed-preview',
                  year=1, catalog=CATALOG)
    assert html.count('value="signed-preview"') == 2
    # Xac nhan/huy va dang xuat POST deu phai co CSRF. Kiem tra tung form,
    # khong phu thuoc tong so token tren toan trang.
    from html.parser import HTMLParser
    class FormParser(HTMLParser):
        def __init__(self):
            super().__init__(); self.forms=[]; self.current=None
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if tag=='form':
                self.current={'action':attrs.get('action',''),'method':attrs.get('method','get').lower(),'inputs':{}}
                self.forms.append(self.current)
            elif tag=='input' and self.current is not None:
                self.current['inputs'][attrs.get('name')]=attrs.get('value')
        def handle_endtag(self,tag):
            if tag=='form': self.current=None
    parser=FormParser(); parser.feed(html)
    for endpoint in ('admin.subject_confirm','admin.subject_cancel','auth.logout'):
        forms=[f for f in parser.forms if f['action']=='/'+endpoint]
        assert len(forms)==1 and forms[0]['method']=='post'
        assert forms[0]['inputs'].get('csrf_token')=='csrf-test'
        if endpoint!='auth.logout': assert forms[0]['inputs'].get('preview_token')=='signed-preview' 


def test_users(env):
    html = render(env, 'users', rows=[ACCOUNT], roles=[{'ma_vai_tro': 1, 'ten_vai_tro': 'GIAO_VIEN'}], keyword='', role='')
    assert 'type="password"' in html
    assert 'mat_khau_hash' not in html
    assert 'name="ds_vai_tro"' in html


def test_assignments(env):
    options = {'ds_nam_hoc': YEARS, 'ds_lop': [{'ma_lop': 1, 'ten_lop': '10A1', 'ma_nam_hoc': 1, 'ma_khoi': 10}],
               'ds_hoc_ky': [{'ma_hk': 1, 'ten_hk': 'HK1', 'ma_nam_hoc': 1}],
               'ds_mon': [MON], 'ds_tai_khoan': [ACCOUNT], 'ds_giao_vien': [ACCOUNT]}
    html = render(env, 'assignments', options=options, rows=[{'ma_phan_cong': 1, 'ma_nd': 2, 'ma_lop': 1, 'ma_mon': 1}],
                  year='1', year_names={1: '2026–2027'}, account_names={2: 'Giáo viên A'},
                  class_names={1: '10A1'}, class_years={1: '2026–2027'}, subject_names={1: 'Toán'})
    assert '10A1' in html and 'HK1' in html and 'csrf-test' in html


def test_rules_read_only(env):
    html = render(env, 'rules', values={'tuoi_toi_thieu': 15, 'tuoi_toi_da': 20, 'si_so_toi_da': 40}, allow_update=False)
    assert 'readonly' in html and 'disabled' in html


def test_error_escapes_text(env):
    html = render(env, 'error', message='<script>test</script>', code='STALE_DATA')
    assert '<script>test</script>' not in html and 'tải lại danh mục' in html
