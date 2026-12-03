from datetime import date

import pytest

from app.extensions import db
from app.models import KhoiLop, NamHoc, NguoiDung
from app.models.enums import GioiTinh, KetQuaRenLuyen, enum_label
from app.services import admin_service, student_service
from tests.conftest import login_as


def test_password_admin_only(client, school):
    admin, teacher, staff = (school[key] for key in ('admin', 'teacher', 'staff'))
    admin.set_password('Admin-Test-123')
    teacher.set_password('Teacher-Old-123')
    db.session.commit()
    target_id = teacher.ma_nd
    url = f'/admin/users/{target_id}/password'
    payload = {'mat_khau_admin': 'Admin-Test-123', 'mat_khau_moi': 'Teacher-New-123',
               'xac_nhan_mat_khau': 'Teacher-New-123'}
    assert client.post(url, data=payload).status_code == 302
    for account in (teacher, staff):
        login_as(client, account)
        assert client.get(url).status_code == 403
        assert client.post(url, data=payload).status_code == 403
        assert db.session.get(NguoiDung, target_id).check_password('Teacher-Old-123')
    with pytest.raises(admin_service.AdminServiceError) as error:
        admin_service.dat_lai_mat_khau(teacher.ma_nd, target_id, 'Teacher-Old-123',
                                       'Teacher-New-123', 'Teacher-New-123')
    assert error.value.status == 403
    login_as(client, admin)
    assert client.get(url).status_code == 200
    assert client.post(url, data={**payload, 'mat_khau_admin': 'wrong'}).status_code == 400
    assert client.post(url, data={**payload, 'xac_nhan_mat_khau': 'different'}).status_code == 400
    assert client.post(url, data={**payload, 'mat_khau_moi': 'short', 'xac_nhan_mat_khau': 'short'}).status_code == 400
    assert client.post('/admin/users/999999/password', data=payload).status_code == 404
    assert db.session.get(NguoiDung, target_id).check_password('Teacher-Old-123')
    app = client.application
    app.config['WTF_CSRF_ENABLED'] = True
    assert client.post(url, data=payload).status_code == 400
    app.config['WTF_CSRF_ENABLED'] = False
    assert client.post(url, data=payload).status_code == 302
    db.session.expire_all()
    target = db.session.get(NguoiDung, target_id)
    assert target.check_password('Teacher-New-123')
    assert not target.check_password('Teacher-Old-123')
    assert target.mat_khau_hash != 'Teacher-New-123'


def test_student_date_and_non_adjacent_year(client, school):
    current = date.today().year
    years = [NamHoc(ten_nam_hoc=str(y), ngay_bat_dau=date(y, 1, 1), ngay_ket_thuc=date(y, 12, 31))
             for y in (current-3, current-1, current, current+1)]
    grade = KhoiLop(ten_khoi='11')
    db.session.add_all(years + [grade])
    db.session.commit()
    birth = date(current-16, 1, 1)
    form = {'ho_ten': 'Học sinh kiểm thử', 'gioi_tinh': 'NU', 'ngay_sinh': birth.strftime('%d/%m/%Y'),
            'dia_chi': 'Địa chỉ kiểm thử', 'ma_nam_hoc': str(years[2].ma_nam_hoc),
            'ma_khoi': str(grade.ma_khoi), 'truong_cu': 'Trường cũ',
            'ma_nam_hoc_truoc': str(years[0].ma_nam_hoc), 'diem_tb_ca_nam': '8.0',
            'ket_qua_ren_luyen': 'DAT'}
    preview = student_service.preview_student(form)
    assert preview['student']['ngay_sinh'] == birth
    assert preview['prior']['ma_nam_hoc'] == years[0].ma_nam_hoc
    for invalid in ('31/02/2010', '01/13/2010', '1/1/2010', '20100101'):
        with pytest.raises(student_service.StudentServiceError):
            student_service.preview_student({**form, 'ngay_sinh': invalid})
    for invalid_year in years[2:]:
        with pytest.raises(student_service.StudentServiceError):
            student_service.preview_student({**form, 'ma_nam_hoc_truoc': str(invalid_year.ma_nam_hoc)})
    assert enum_label(GioiTinh.NU) == 'NỮ'
    assert enum_label(KetQuaRenLuyen.CHUA_DAT) == 'CHƯA ĐẠT'
    login_as(client, school['staff'])
    response = client.get('/students/new')
    assert response.status_code == 200
    assert 'DD/MM/YYYY' in response.get_data(as_text=True)
    response = client.post('/students/new', data=form)
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert birth.strftime('%d/%m/%Y') in html and 'NỮ' in html and 'ĐẠT' in html
    student = student_service.create_student(form)
    response = client.get(f'/students/{student.ma_hs}/edit')
    assert birth.strftime('%d/%m/%Y') in response.get_data(as_text=True)
