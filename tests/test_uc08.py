from datetime import date,timedelta
from decimal import Decimal
import pytest
from app.extensions import db
from app.models import Diem,MonHoc,PhanLop
from app.services import grade_service as svc
from app.services.grade_service import GradeServiceError
from tests.conftest import add_all_scores,add_columns

def report(school):
    return svc.get_class_report(school["year"].ma_nam_hoc,school["semester"].ma_hk,school["subject"].ma_mon)

def test_report_calculates_pass_rate_and_official_status(school):
    cols=add_columns(school); s1,s2=school["students"]
    values=[(s1,cols[0],9),(s1,cols[1],7),(s1,cols[2],4),(s2,cols[0],3),(s2,cols[1],3),(s2,cols[2],3)]
    db.session.add_all([Diem(ma_hs=s.ma_hs,ma_cot_diem=c.ma_cot_diem,gia_tri=v) for s,c,v in values])
    school["book"].trang_thai_luu="CHINH_THUC"; school["book"].trang_thai_khoa="KHOA"; db.session.commit()
    result=report(school); row=result["rows"][0]
    assert result["report_date"]==date(2001,1,15)
    assert (row["headcount"],row["achieved"],row["missing"])==(2,1,0)
    assert row["rate"]==Decimal("50.0") and row["status"]=="CHÍNH THỨC"

def test_report_roster_is_based_on_semester_end_date(school):
    school["placements"][1].tu_ngay=date(2001,2,1); db.session.commit()
    row=report(school)["rows"][0]
    assert row["headcount"]==1 and row["missing"]==1 and row["rate"] is None

def test_missing_score_keeps_rate_blank(school):
    cols=add_columns(school); s1,s2=school["students"]
    db.session.add_all([Diem(ma_hs=s1.ma_hs,ma_cot_diem=c.ma_cot_diem,gia_tri=8) for c in cols])
    db.session.add_all([Diem(ma_hs=s2.ma_hs,ma_cot_diem=c.ma_cot_diem,gia_tri=8) for c in cols[:2]])
    db.session.commit(); row=report(school)["rows"][0]
    assert row["missing"]==1 and row["rate"] is None

def test_ongoing_semester_is_temporary_but_rate_can_be_shown(school):
    cols=add_columns(school); add_all_scores(school,cols)
    school["semester"].ngay_ket_thuc=date.today()+timedelta(days=30)
    school["book"].trang_thai_khoa="KHOA"; db.session.commit()
    row=report(school)["rows"][0]
    assert row["status"]=="TẠM THỜI" and row["rate"]==Decimal("100.0")

def test_future_semester_is_rejected(school):
    school["semester"].ngay_bat_dau=date.today()+timedelta(days=30); db.session.commit()
    with pytest.raises(GradeServiceError,match="chưa bắt đầu"): report(school)

def test_semester_must_belong_to_selected_school_year(school):
    with pytest.raises(GradeServiceError,match="không thuộc năm học"):
        svc.get_class_report(99999,school["semester"].ma_hk,school["subject"].ma_mon)

@pytest.mark.parametrize("filters",[(None,1,1),(1,None,1),(1,1,None)])
def test_report_requires_all_filters(filters):
    with pytest.raises(GradeServiceError,match="Vui lòng chọn"): svc.get_class_report(*filters)

def test_class_without_gradebook_is_reported_as_missing(school):
    db.session.delete(school["book"]); db.session.commit()
    row=report(school)["rows"][0]
    assert row["headcount"]==2 and row["missing"]==2 and row["rate"] is None
    assert "Chưa có bảng điểm" in row["notes"]

def test_no_class_applies_subject_returns_business_error(school):
    unused=MonHoc(ten_mon="Vật lý"); db.session.add(unused); db.session.commit()
    with pytest.raises(GradeServiceError,match="Không có lớp nào"):
        svc.get_class_report(school["year"].ma_nam_hoc,school["semester"].ma_hk,unused.ma_mon)

def test_zero_student_class_does_not_divide_by_zero(school):
    PhanLop.query.filter_by(ma_lop=school["class"].ma_lop).delete(); db.session.commit()
    row=report(school)["rows"][0]
    assert row["headcount"]==0 and row["rate"] is None and "Sĩ số bằng 0" in row["notes"]
