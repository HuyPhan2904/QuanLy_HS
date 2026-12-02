from pathlib import Path
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from alembic.config import Config
import importlib.util, os
root=Path(__file__).resolve().parents[1]
cfg=Config();cfg.set_main_option('script_location',str(root/'migrations'));sd=ScriptDirectory.from_config(cfg)
assert sd.get_heads()==['20261202_uml_complete'], sd.get_heads()
print('HEAD:',sd.get_heads())
def load(path):
    s=importlib.util.spec_from_file_location(path.stem,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
migrations=[load(next((root/'migrations/versions').glob(name+'*.py'))) for name in ('611014e58063','3c5a66e0e4cd','b3a9d1c7e205','20261202_merge_heads','20261202_nguoi3','20261202_unified','20261202_uml_complete')]
# actual original revision upgrade functions, not an approximated legacy schema
for scenario in ('empty','populated','ambiguous','existing_unified','mismatch_rollback'):
    with sa.create_engine('sqlite:///:memory:').connect() as c:
        c.exec_driver_sql('PRAGMA foreign_keys=OFF'); c.commit()
        with c.begin(), Operations.context(MigrationContext.configure(c,opts={'transactional_ddl':True})):
            for m in migrations[:3]:m.upgrade()
        if scenario!='empty':
            with c.begin():
                for sql in ["INSERT INTO hoc_sinh(ma_hs,ho_ten,gioi_tinh) VALUES(1,'HS','Nam')","INSERT INTO khoi_lop VALUES(1,'10')","INSERT INTO mon_hoc VALUES(1,'Toán')","INSERT INTO nam_hoc VALUES(1,'2026-2027')","INSERT INTO nguoi_dung VALUES(1,'gv','legacy-hash','Teacher','GIAO_VIEN')","INSERT INTO hoc_ky(ma_hk,ma_nam_hoc,ten_hk,ngay_bat_dau,ngay_ket_thuc) VALUES(1,1,'HK1','2026-09-01','2027-01-15'),(2,1,'HK2','2027-01-16','2027-05-31')","INSERT INTO lop VALUES(1,'10A1',1,1)","INSERT INTO khoi_mon_hoc VALUES(1,1)","INSERT INTO phan_cong_giang_day VALUES(1,1,1,1)","INSERT INTO phan_lop(ma_hs,ma_lop,tu_ngay,den_ngay) VALUES(1,1,'2026-09-01',NULL)","INSERT INTO bang_diem(ma_bang_diem,ma_phan_cong,ma_hk,trang_thai_luu,trang_thai_khoa) VALUES(1,1,1,'TAM','MO'),(2,1,2,'CHINH_THUC','KHOA')","INSERT INTO cot_diem(ma_cot_diem,ma_bang_diem,loai_diem,lan_thu,he_so) VALUES(1,2,'THI',1,3)","INSERT INTO diem(ma_diem,ma_cot_diem,ma_hs,gia_tri) VALUES(1,1,1,8.25)","INSERT INTO lich_su_diem(ma_lich_su,ma_diem,ma_nd,diem_moi) VALUES(1,1,1,8.25)","INSERT INTO quy_dinh VALUES('SI_SO_TOI_DA','35')","INSERT INTO thong_tin_tiep_nhan(ma_thong_tin_ts,ma_hs,loai_tiep_nhan,ngay_tiep_nhan) VALUES(1,1,1,'2026-08-01')"]: c.exec_driver_sql(sql)
                if scenario=='ambiguous': c.exec_driver_sql("INSERT INTO nam_hoc VALUES(2,'2027-2028')")
        def run(ms):
            c.exec_driver_sql('BEGIN IMMEDIATE')
            try:
                with Operations.context(MigrationContext.configure(c,opts={'transactional_ddl':True})):
                    for m in ms:m.upgrade()
                c.commit()
            except Exception:c.rollback();raise
        if scenario=='ambiguous':
            try:run(migrations[3:]);raise AssertionError('missing mapping accepted')
            except RuntimeError as e: assert 'KHOI_MON_HOC_YEAR_MAP' in str(e)
            assert 'vai_tro' in [x['name'] for x in sa.inspect(c).get_columns('nguoi_dung')]
            c.rollback();os.environ['KHOI_MON_HOC_YEAR_MAP']='{"1:1":[1]}'
        if scenario in ('existing_unified','mismatch_rollback'):
            run(migrations[3:6])
            if scenario=='mismatch_rollback':
                with c.begin():c.exec_driver_sql("UPDATE quy_dinh SET gia_tri='36' WHERE ten_quy_dinh='SI_SO_TOI_DA'")
                try:run(migrations[6:]);raise AssertionError('mismatch accepted')
                except RuntimeError as e:assert 'legacy' in str(e)
                assert 'lich_su_quy_dinh' in sa.inspect(c).get_table_names();c.rollback()
                with c.begin():c.exec_driver_sql("UPDATE quy_dinh SET gia_tri='35' WHERE ten_quy_dinh='SI_SO_TOI_DA'")
            run(migrations[6:])
        else:run(migrations[3:])
        assert not c.exec_driver_sql('PRAGMA foreign_key_check').fetchall()
        assert 'lich_su_quy_dinh' not in sa.inspect(c).get_table_names()
        assert 'ma_quy_dinh' in [col['name'] for col in sa.inspect(c).get_columns('quy_dinh')]
        if scenario!='empty':
            assert c.exec_driver_sql('SELECT count(*) FROM phan_cong_giang_day').scalar()==2
            assert c.exec_driver_sql('SELECT count(*) FROM bang_diem').scalar()==2
            assert c.exec_driver_sql('SELECT gia_tri FROM diem WHERE ma_diem=1').scalar()==8.25
            assert c.exec_driver_sql('SELECT ma_nd FROM diem WHERE ma_diem=1').scalar()==1
            assert c.exec_driver_sql('SELECT diem_moi FROM lich_su_diem WHERE ma_lich_su=1').scalar()==8.25
            assert c.exec_driver_sql('SELECT mat_khau_hash FROM nguoi_dung').scalar()=='legacy-hash'
            assert c.exec_driver_sql('SELECT si_so_toi_da FROM quy_dinh').scalar()==35
            assert c.exec_driver_sql('SELECT count(*) FROM ket_qua_mon_hoc').scalar()==1
            assert c.exec_driver_sql('SELECT gioi_tinh FROM hoc_sinh').scalar()=='NAM'
        print('PASS:',scenario)
        os.environ.pop('KHOI_MON_HOC_YEAR_MAP',None)
