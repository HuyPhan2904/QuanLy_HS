from pathlib import Path
from flask_migrate import upgrade
from sqlalchemy import text,inspect
from app import create_app
from app.extensions import db


def test_upgrade_from_legacy_heads(tmp_path, monkeypatch):
    monkeypatch.delenv("KHOI_MON_HOC_YEAR_MAP", raising=False)
    path=tmp_path/'migration.db'
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite:///'+path.as_posix(),'SECRET_KEY':'migration-test'})
    migrations=str(Path(__file__).resolve().parents[1]/'migrations')
    with app.app_context():
        upgrade(directory=migrations,revision='3c5a66e0e4cd')
        upgrade(directory=migrations,revision='b3a9d1c7e205')
        # Legacy data with one school year; the two HK assignments must be split.
        with db.engine.begin() as c:
            for sql in ["INSERT INTO nam_hoc VALUES(1,'2026-2027')","INSERT INTO khoi_lop VALUES(1,'10')","INSERT INTO mon_hoc VALUES(1,'Toán')","INSERT INTO nguoi_dung VALUES(1,'legacy','legacy-hash','Teacher','GIAO_VIEN')","INSERT INTO hoc_ky(ma_hk,ma_nam_hoc,ten_hk,ngay_bat_dau,ngay_ket_thuc) VALUES(1,1,'HK1','2026-09-01','2027-01-15'),(2,1,'HK2','2027-01-16','2027-05-31')","INSERT INTO lop VALUES(1,'10A1',1,1)","INSERT INTO khoi_mon_hoc VALUES(1,1)","INSERT INTO phan_cong_giang_day VALUES(1,1,1,1)","INSERT INTO bang_diem(ma_bang_diem,ma_phan_cong,ma_hk,trang_thai_luu,trang_thai_khoa) VALUES(1,1,1,'TAM','MO'),(2,1,2,'TAM','MO')"]:
                c.execute(text(sql))
        upgrade(directory=migrations,revision='head')
        with db.engine.connect() as c:
            assert c.execute(text('SELECT version_num FROM alembic_version')).scalar_one()=='20261202_unified'
            assert c.execute(text('SELECT count(*) FROM phan_cong_giang_day')).scalar_one()==2
            assert c.execute(text('SELECT count(*) FROM bang_diem')).scalar_one()==2
            assert c.execute(text('SELECT count(*) FROM nguoi_dung_vai_tro')).scalar_one()==1
            assert c.execute(text('SELECT count(*) FROM khoi_mon_hoc')).scalar_one()==1
            assert c.execute(text('SELECT count(*) FROM lich_su_quy_dinh')).scalar_one()==1
            assert c.exec_driver_sql('PRAGMA foreign_key_check').fetchall()==[]
            assert c.exec_driver_sql('PRAGMA foreign_keys').scalar()==1
