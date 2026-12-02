from tests.conftest import login_as

def test_report_api_requires_login(client):
    assert client.get("/reports/api/options").status_code==302

def test_report_api_is_admin_only(client,school):
    login_as(client,school["teacher"])
    assert client.get("/reports/api/options").status_code==403

def test_admin_can_read_report_options(client,school):
    login_as(client,school["admin"]); response=client.get("/reports/api/options")
    assert response.status_code==200 and "years" in response.get_json()

def test_teacher_cannot_lock_gradebook_via_api(client,school):
    login_as(client,school["teacher"])
    response=client.post("/reports/api/lock",json={"ma_bang_diem":school["book"].ma_bang_diem,"lock":True})
    assert response.status_code==403

def test_lock_api_rejects_non_boolean_flag(client,school):
    login_as(client,school["admin"])
    response=client.post("/reports/api/lock",json={"ma_bang_diem":school["book"].ma_bang_diem,"lock":"true"})
    assert response.status_code==400

def test_unknown_url_returns_404(client):
    assert client.get("/this-url-is-not-defined").status_code==404

def test_gradebook_api_requires_login(client):
    assert client.get("/gradebooks/api/data").status_code==302

def test_assigned_teacher_can_load_gradebook(client,school):
    login_as(client,school["teacher"])
    response=client.get("/gradebooks/api/data",query_string={"ma_phan_cong":school["assignment"].ma_phan_cong,"ma_hk":school["semester"].ma_hk})
    assert response.status_code==200 and response.get_json()["success"] is True

def test_unassigned_teacher_cannot_load_gradebook(client,school):
    login_as(client,school["other"])
    response=client.get("/gradebooks/api/data",query_string={"ma_phan_cong":school["assignment"].ma_phan_cong,"ma_hk":school["semester"].ma_hk})
    assert response.status_code==400

def test_save_api_rejects_missing_required_fields(client,school):
    login_as(client,school["teacher"]); response=client.post("/gradebooks/api/save",json={"entries":[]})
    assert response.status_code==400 and response.get_json()["success"] is False

def test_column_api_rejects_missing_fields(client,school):
    login_as(client,school["teacher"]); response=client.post("/gradebooks/api/columns",json={"loai_diem":"15P"})
    assert response.status_code==400 and response.get_json()["success"] is False
