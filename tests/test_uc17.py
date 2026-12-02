from datetime import datetime
import pytest
from app.extensions import db
from app.services import grade_service as svc
from app.services.grade_service import GradeServiceError
from tests.conftest import add_all_scores,add_columns

def test_admin_locks_complete_official_book_and_audit_data_is_saved(school):
    cols=add_columns(school); add_all_scores(school,cols); school["book"].trang_thai_luu="CHINH_THUC"; db.session.commit()
    row=svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,True)
    assert row.trang_thai_khoa=="KHOA" and row.ma_nd_cap_nhat_trang_thai==school["admin"].ma_nd
    assert isinstance(row.thoi_diem_cap_nhat_trang_thai,datetime)

def test_cannot_lock_draft_book(school):
    with pytest.raises(GradeServiceError,match="lưu chính thức"):
        svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,True)

def test_cannot_lock_without_required_column_structure(school):
    add_columns(school,("15P","1T")); school["book"].trang_thai_luu="CHINH_THUC"; db.session.commit()
    with pytest.raises(GradeServiceError,match="cơ cấu cột điểm"):
        svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,True)

def test_cannot_lock_if_a_student_score_is_missing(school):
    add_columns(school); school["book"].trang_thai_luu="CHINH_THUC"; db.session.commit()
    with pytest.raises(GradeServiceError,match="Chưa đủ điểm"):
        svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,True)

def test_cannot_lock_empty_class(school):
    from app.models import PhanLop
    add_columns(school); PhanLop.query.filter_by(ma_lop=school["class"].ma_lop).delete()
    school["book"].trang_thai_luu="CHINH_THUC"; db.session.commit()
    with pytest.raises(GradeServiceError,match="chưa có học sinh"):
        svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,True)

def test_cannot_lock_twice(school):
    cols=add_columns(school); add_all_scores(school,cols)
    school["book"].trang_thai_luu="CHINH_THUC"; school["book"].trang_thai_khoa="KHOA"; db.session.commit()
    with pytest.raises(GradeServiceError,match="hiện đã khóa"):
        svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,True)

def test_admin_unlocks_locked_book_and_audit_data_changes(school):
    school["book"].trang_thai_khoa="KHOA"; db.session.commit()
    row=svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,False)
    assert row.trang_thai_khoa=="MO" and row.ma_nd_cap_nhat_trang_thai==school["admin"].ma_nd
    assert row.thoi_diem_cap_nhat_trang_thai is not None

def test_cannot_unlock_book_that_is_already_open(school):
    with pytest.raises(GradeServiceError,match="hiện không bị khóa"):
        svc.change_lock_status(school["book"].ma_bang_diem,school["admin"].ma_nd,False)
