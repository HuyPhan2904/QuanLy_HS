"""Kiểm thử các yêu cầu bổ sung sau khi đối chiếu UML/BR-01..12."""
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.orm import configure_mappers
from app.extensions import db
from app.models import (HocSinh, ThongTinTiepNhan, KetQuaMonHoc, Diem, QuyDinh,
                        PhanLop, Lop, HocKy, NamHoc, MonHoc, KhoiLop, KhoiMonHoc,
                        PhanCongGiangDay, NguoiDung, VaiTro, BangDiem, CotDiem, KetQuaNamHoc)
from app.models import enums
from app.services import student_service as student, grade_service as grade
from tests.conftest import add_columns, login_as
from tests.test_integration_sync import new_year


def test_all_business_classes_and_enum_contract():
    configure_mappers()
    assert len({c.__tablename__ for c in (HocSinh, ThongTinTiepNhan, KetQuaMonHoc, Diem,
        QuyDinh, PhanLop, Lop, HocKy, NamHoc, MonHoc, KhoiLop, KhoiMonHoc,
        PhanCongGiangDay, NguoiDung, VaiTro, BangDiem, CotDiem, KetQuaNamHoc)}) == 18
    for name in ('TrangThaiHocSinh','GioiTinh','LoaiTiepNhan','PhuongThucTuyenSinh',
                 'KetQuaLenLop','KetQuaRenLuyen','TrangThaiApDung','LoaiDanhGia',
                 'TrangThaiBangDiem','TrangThaiTaiKhoan'):
        assert issubclass(getattr(enums, name), enums.Enum)
    assert enums.LOAI_DIEM['15P'].value == '15_PHUT'
    assert enums.TRANG_THAI_BANG_DIEM['KHOA'].value == 'DA_KHOA'
    assert 'lich_su_quy_dinh' not in db.Model.metadata.tables
    assert 'quy_dinh' in db.Model.metadata.tables


def intake_form(school):
    y, _, _, l, _ = new_year(school)
    return dict(ho_ten='Học sinh kiểm thử', gioi_tinh='KHAC',
                ngay_sinh=date.today().replace(year=date.today().year-16).isoformat(),
                dia_chi='Địa chỉ kiểm thử', ma_nam_hoc=str(y.ma_nam_hoc), ma_khoi=str(l.ma_khoi),
                phuong_thuc='THI_TUYEN', diem_xet_tuyen='8.5')


def test_intake_preview_does_not_write(school):
    form = intake_form(school)
    before = HocSinh.query.count()
    preview = student.preview_student(form)
    assert preview['intake']['loai_tiep_nhan'] == 1
    assert HocSinh.query.count() == before and ThongTinTiepNhan.query.count() == 0
    s = student.create_student(form)
    assert s.thong_tin_tiep_nhan.diem_xet_tuyen == Decimal('8.5')
    assert s.trang_thai == 'CHO_PHAN_LOP' and s.kiem_tra_tuoi(15,20)
    with pytest.raises(student.StudentServiceError,match='trùng'):
        student.create_student(form)
    assert HocSinh.query.count() == before+1


def test_ket_qua_mon_hoc_derived_and_author(school):
    cols = add_columns(school)
    sid = school['students'][0].ma_hs
    actor = school['teacher'].ma_nd
    bid = school['book'].ma_bang_diem
    grade.save_scores(bid, actor, [dict(ma_hs=sid, ma_cot_diem=cols[0].ma_cot_diem, gia_tri='8.0')])
    result = KetQuaMonHoc.query.filter_by(ma_hs=sid, ma_bang_diem=bid).one()
    assert result.diem_trung_binh is None and not result.dat
    grade.save_scores(bid, actor, [dict(ma_hs=sid, ma_cot_diem=c.ma_cot_diem, gia_tri=value)
                                   for c,value in zip(cols,['8.0','7.0','6.0'])])
    assert result.diem_trung_binh == Decimal('6.7') and result.dat
    assert all(d.ma_nd==actor and d.kiem_tra_hop_le() for d in Diem.query.all())
    loaded = grade.get_gradebook_data(school['assignment'].ma_phan_cong,school['semester'].ma_hk,actor)
    assert loaded['averages'][str(sid)] == Decimal('6.7')


def test_saved_score_blank_is_not_silent_delete(school):
    cols = add_columns(school)
    actor = school['teacher'].ma_nd
    bid = school['book'].ma_bang_diem
    item = dict(ma_hs=school['students'][0].ma_hs,ma_cot_diem=cols[0].ma_cot_diem,gia_tri='8.0')
    grade.save_scores(bid,actor,[item])
    with pytest.raises(grade.GradeServiceError,match='không bỏ trống'):
        grade.save_scores(bid,actor,[dict(item,gia_tri='')])
    assert Diem.query.one().gia_tri == Decimal('8.0')


def test_save_receipt_is_atomic_idempotent_and_private(school):
    cols = add_columns(school)
    book = school['book']
    pc = school['assignment'].ma_phan_cong
    hk = school['semester'].ma_hk
    actor = school['teacher'].ma_nd
    data = grade.get_gradebook_data(pc,hk,actor)
    version = book.phien_ban
    layout = [dict(id=c.ma_cot_diem,type=c.loai_diem,attempt=c.lan_thu) for c in cols]
    entries = [dict(ma_hs=school['students'][0].ma_hs,ma_cot_diem=cols[0].ma_cot_diem,gia_tri='8.0')]
    request_id = str(uuid4())
    assert not grade.save_request_status(actor, request_id)['saved']
    first = grade.save_gradebook_layout(pc,hk,actor,version,data['roster_version'],layout,entries,request_id=request_id,reviewed_students=[])
    again = grade.save_gradebook_layout(pc,hk,actor,version,data['roster_version'],layout,entries,request_id=request_id,reviewed_students=[])
    assert again['saved'] and again['phien_ban']==first['phien_ban'] and Diem.query.count()==1
    assert grade.save_request_status(actor,request_id)['saved']
    assert not grade.save_request_status(school['other'].ma_nd,request_id)['saved']
    with pytest.raises(grade.GradeServiceError,match='nội dung khác'):
        grade.save_gradebook_layout(pc,hk,actor,version,data['roster_version'],layout,[dict(entries[0],gia_tri='7.0')],request_id=request_id,reviewed_students=[])


def test_allocation_receipt_status_and_roster(school):
    form = intake_form(school)
    s = student.create_student(form)
    year, block = int(form['ma_nam_hoc']), int(form['ma_khoi'])
    proposal = student.propose_allocation(year,block,[s.ma_hs])
    rid = str(uuid4()); actor = school['staff'].ma_nd
    assert not student.allocation_status(rid,actor)['saved']
    assert student.confirm_allocation(proposal['snapshot'],proposal['version'],rid,actor)==1
    receipt = student.allocation_status(rid,actor)
    assert receipt['year']==year and receipt['grade']==block and receipt['count']==1
    report = student.allocation_result(year,block,receipt['on'])
    assert sum(len(r['students']) for r in report['rows'])==1


def test_uc03_http_preview_cancel_and_confirm(client,school):
    login_as(client,school['staff'])
    form = intake_form(school)
    before = HocSinh.query.count()
    page = client.post('/students/new',data=form)
    assert page.status_code==200 and HocSinh.query.count()==before
    from html.parser import HTMLParser
    class TokenParser(HTMLParser):
        token = None
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if tag=='input' and attrs.get('name')=='token': self.token=attrs.get('value')
    parser=TokenParser(); parser.feed(page.get_data(as_text=True)); assert parser.token
    assert client.post('/students/new/cancel').status_code==302
    assert client.post('/students/new/confirm',data={'token':parser.token}).status_code==400
    assert HocSinh.query.count()==before
    page=client.post('/students/new',data=form); parser.feed(page.get_data(as_text=True))
    assert client.post('/students/new/confirm',data={'token':parser.token}).status_code==302
    assert HocSinh.query.count()==before+1


def test_transfer_points_require_review_and_keep_old_scores(school):
    from app.services import admin_service as admin
    y,hk,_,l1,l2 = new_year(school)
    staff = school['staff'].ma_nd
    teacher = school['teacher'].ma_nd
    other = school['other'].ma_nd
    actor = school['admin'].ma_nd
    sid = school['students'][0].ma_hs
    subject_id = school['subject'].ma_mon
    preview = admin.yeu_cau_them_mon(actor,y.ma_nam_hoc,l1.ma_khoi,ma_mon_chon=subject_id)
    admin.xac_nhan_them_mon(actor,preview,preview['phien_ban_goc'])
    a = admin.phan_cong_giang_day(actor,teacher,l1.ma_lop,subject_id,hk.ma_hk)
    b = admin.phan_cong_giang_day(actor,other,l2.ma_lop,subject_id,hk.ma_hk)
    db.session.add(PhanLop(ma_hs=sid,ma_lop=l1.ma_lop,tu_ngay=date.today()-timedelta(days=3)))
    db.session.commit()
    old_data = grade.get_gradebook_data(a['ma_phan_cong'],hk.ma_hk,teacher)
    old_col = old_data['columns'][0]
    grade.save_scores(a['ma_bang_diem'],teacher,[dict(ma_hs=sid,ma_cot_diem=old_col.ma_cot_diem,gia_tri='8.0')])
    student.move_student(sid,l2.ma_lop)
    data = grade.get_gradebook_data(b['ma_phan_cong'],hk.ma_hk,other)
    assert data['transfer_hints'][str(sid)] and not data['scores']
    cols = data['columns']
    layout = [dict(id=c.ma_cot_diem,type=c.loai_diem,attempt=c.lan_thu) for c in cols]
    entries = [dict(ma_hs=sid,ma_cot_diem=cols[0].ma_cot_diem,gia_tri='8.0')]
    version = data['gradebook'].phien_ban
    with pytest.raises(grade.GradeServiceError,match='đối chiếu'):
        grade.save_gradebook_layout(b['ma_phan_cong'],hk.ma_hk,other,version,data['roster_version'],layout,entries,reviewed_students=[])
    grade.save_gradebook_layout(b['ma_phan_cong'],hk.ma_hk,other,version,data['roster_version'],layout,entries,reviewed_students=[sid])
    assert Diem.query.filter_by(ma_cot_diem=old_col.ma_cot_diem,ma_hs=sid).one().gia_tri == Decimal('8.0')
    assert Diem.query.count()==2
