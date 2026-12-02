from io import BytesIO
import pytest
from openpyxl import load_workbook
from app.extensions import db
from app.models import Diem,HocSinh,PhanLop
from tests.conftest import add_columns,login_as

@pytest.mark.parametrize("count",[38,42])
def test_export_contains_actual_roster_size(client,school,count):
    cols=add_columns(school)
    for i in range(2,count):
        student=HocSinh(ho_ten=f"Học sinh {i+1:02d}"); db.session.add(student); db.session.flush()
        db.session.add(PhanLop(ma_hs=student.ma_hs,ma_lop=school["class"].ma_lop))
    db.session.flush()
    roster=HocSinh.query.join(PhanLop,PhanLop.ma_hs==HocSinh.ma_hs).filter(PhanLop.ma_lop==school["class"].ma_lop).all()
    db.session.add_all([Diem(ma_cot_diem=c.ma_cot_diem,ma_hs=s.ma_hs,gia_tri=7.5) for s in roster for c in cols]); db.session.commit()
    login_as(client,school["teacher"])
    response=client.get("/exports/grades.xlsx",query_string={"ma_phan_cong":school["assignment"].ma_phan_cong,"ma_hk":school["semester"].ma_hk})
    assert response.status_code==200 and "spreadsheetml" in response.mimetype
    ws=load_workbook(BytesIO(response.data),data_only=True).active
    assert ws.max_row==count+3

def test_teacher_cannot_export_other_teachers_gradebook(client,school):
    login_as(client,school["other"])
    response=client.get("/exports/grades.xlsx",query_string={"ma_phan_cong":school["assignment"].ma_phan_cong,"ma_hk":school["semester"].ma_hk})
    assert response.status_code==400

def test_export_requires_existing_gradebook(client,school):
    login_as(client,school["teacher"])
    response=client.get("/exports/grades.xlsx",query_string={"ma_phan_cong":school["assignment"].ma_phan_cong,"ma_hk":99999})
    assert response.status_code in (400,404)
