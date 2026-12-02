from decimal import Decimal
import pytest
from app.extensions import db
from app.models import Diem, LichSuDiem
from app.services import grade_service as svc
from app.services.grade_service import GradeServiceError
from app.services.grade_validation import GradeValidationError
from tests.conftest import add_columns

def entry(student, col, value):
    return {"ma_hs":student.ma_hs, "ma_cot_diem":col.ma_cot_diem, "gia_tri":value}

def test_add_and_edit_score_create_history(school):
    cols=add_columns(school); bid=school["book"].ma_bang_diem; tid=school["teacher"].ma_nd; st=school["students"][0]
    # BR-05: 9.25 khong con hop le; 9.2 la diem hop le de test lich su.
    svc.save_scores(bid,tid,[entry(st,cols[0],"6.0")]); svc.save_scores(bid,tid,[entry(st,cols[0],"9.2")])
    assert Diem.query.count()==1 and LichSuDiem.query.count()==2
    history=LichSuDiem.query.order_by(LichSuDiem.ma_lich_su.desc()).first()
    assert history.diem_cu==Decimal("6.00") and history.diem_moi==Decimal("9.20")

def test_blank_score_is_not_saved_as_zero(school):
    cols=add_columns(school)
    svc.save_scores(school["book"].ma_bang_diem,school["teacher"].ma_nd,[entry(school["students"][0],cols[0]," ")])
    assert Diem.query.count()==0

@pytest.mark.parametrize("bad",[-1,10.01,"abc","NaN","1.234",True,"9.25"])
def test_invalid_score_rolls_back_all_entries(school,bad):
    cols=add_columns(school); students=school["students"]
    with pytest.raises(GradeValidationError):
        svc.save_scores(school["book"].ma_bang_diem,school["teacher"].ma_nd,
            [entry(students[0],cols[0],8),entry(students[1],cols[0],bad)])
    assert Diem.query.count()==0 and LichSuDiem.query.count()==0

def test_duplicate_cell_is_rejected_and_rolled_back(school):
    cols=add_columns(school); item=entry(school["students"][0],cols[0],8)
    with pytest.raises(GradeServiceError,match="bị lặp"):
        svc.save_scores(school["book"].ma_bang_diem,school["teacher"].ma_nd,[item,item])
    assert Diem.query.count()==0

def test_student_or_column_from_another_gradebook_is_rejected(school):
    cols=add_columns(school)
    with pytest.raises(GradeServiceError,match="không thuộc bảng điểm"):
        svc.save_scores(school["book"].ma_bang_diem,school["teacher"].ma_nd,
            [{"ma_hs":9999,"ma_cot_diem":cols[0].ma_cot_diem,"gia_tri":8}])

def test_teacher_not_assigned_is_rejected(school):
    cols=add_columns(school)
    with pytest.raises(GradeServiceError,match="không được phân công"):
        svc.save_scores(school["book"].ma_bang_diem,school["other"].ma_nd,[entry(school["students"][0],cols[0],8)])

def test_locked_gradebook_rejects_score_changes(school):
    cols=add_columns(school); school["book"].trang_thai_khoa="KHOA"; db.session.commit()
    with pytest.raises(GradeServiceError,match="đã khóa"):
        svc.save_scores(school["book"].ma_bang_diem,school["teacher"].ma_nd,[entry(school["students"][0],cols[0],8)])
    assert Diem.query.count()==0

def test_official_save_rejects_missing_scores_and_rolls_back(school):
    cols=add_columns(school)
    with pytest.raises(GradeServiceError,match="Chưa nhập đủ điểm"):
        svc.save_scores(school["book"].ma_bang_diem,school["teacher"].ma_nd,[entry(school["students"][0],cols[0],8)],official=True)
    assert school["book"].trang_thai_luu=="TAM" and Diem.query.count()==0

def test_official_save_succeeds_when_every_cell_is_filled(school):
    cols=add_columns(school); entries=[entry(s,c,7.5) for s in school["students"] for c in cols]
    result=svc.save_scores(school["book"].ma_bang_diem,school["teacher"].ma_nd,entries,official=True)
    assert result["status"]=="CHINH_THUC" and Diem.query.count()==len(entries)

def test_add_column_rejects_invalid_type_and_wrong_teacher(school):
    with pytest.raises(GradeServiceError,match="Loại cột điểm"):
        svc.add_column(school["assignment"].ma_phan_cong,school["semester"].ma_hk,school["teacher"].ma_nd,"MIENG")
    with pytest.raises(GradeServiceError,match="không được phân công"):
        svc.add_column(school["assignment"].ma_phan_cong,school["semester"].ma_hk,school["other"].ma_nd,"15P")

def test_add_column_rejects_sixth_15p_column(school):
    add_columns(school,("15P","15P","15P","15P","15P"))
    with pytest.raises(GradeServiceError,match="tối đa"):
        svc.add_column(school["assignment"].ma_phan_cong,school["semester"].ma_hk,school["teacher"].ma_nd,"15P")
