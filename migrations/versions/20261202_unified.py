"""Dong bo lich su, nam hoc, phan cong va bang diem; bao toan ID cu."""
from datetime import datetime
from alembic import op
import sqlalchemy as sa

revision = '20261202_unified'
down_revision = '20261202_nguoi3'
branch_labels = None
depends_on = None


def upgrade():
    c = op.get_bind()
    if c.dialect.name != 'sqlite' or c.exec_driver_sql('PRAGMA foreign_keys').scalar():
        raise RuntimeError('Chay migration tren ban sao SQLite, foreign_keys OFF trong ket noi migration.')
    if c.exec_driver_sql('PRAGMA foreign_key_check').fetchall():
        raise RuntimeError('Database cu co khoa ngoai sai.')
    overlap=c.execute(sa.text("""SELECT p.ma_hs FROM phan_lop p JOIN phan_lop q ON p.ma_hs=q.ma_hs AND p.ma_lop<q.ma_lop JOIN lop l ON l.ma_lop=p.ma_lop JOIN lop r ON r.ma_lop=q.ma_lop WHERE l.ma_nam_hoc=r.ma_nam_hoc AND (p.den_ngay IS NULL OR q.tu_ngay IS NULL OR p.den_ngay>=q.tu_ngay) AND (q.den_ngay IS NULL OR p.tu_ngay IS NULL OR q.den_ngay>=p.tu_ngay) LIMIT 1""")).first()
    if overlap:
        raise RuntimeError('Du lieu cu co khoang phan lop trung trong nam hoc; doi chieu tren ban sao truoc migration.')
    # Preflight: phan cong cu co pham vi ca nam, chuyen thanh tung HK da ton tai.
    old = c.execute(sa.text('SELECT p.*, l.ma_nam_hoc, l.ma_khoi FROM phan_cong_giang_day p JOIN lop l ON l.ma_lop=p.ma_lop')).mappings().all()
    assignments = []
    for p in old:
        semesters = list(c.execute(sa.text('SELECT ma_hk FROM hoc_ky WHERE ma_nam_hoc=:y ORDER BY ten_hk'), {'y':p['ma_nam_hoc']}).scalars())
        if not semesters:
            raise RuntimeError(f"Phan cong {p['ma_phan_cong']} chua co hoc ky; can doi chieu truoc migration.")
        books = list(c.execute(sa.text('SELECT ma_hk FROM bang_diem WHERE ma_phan_cong=:p'), {'p':p['ma_phan_cong']}).scalars())
        if not set(books).issubset(semesters):
            raise RuntimeError('Bang diem va phan cong khac nam hoc.')
        link = c.execute(sa.text('SELECT ma_ap_dung FROM khoi_mon_hoc WHERE ma_mon=:m AND ma_khoi=:k AND ma_nam_hoc=:y'), {'m':p['ma_mon'],'k':p['ma_khoi'],'y':p['ma_nam_hoc']}).scalar_one()
        assignments.append((dict(p),semesters,link))
    raw = dict(c.execute(sa.text('SELECT ten_quy_dinh, gia_tri FROM quy_dinh')).all())
    rules = [int(raw.get(k,raw.get(k.lower(),d))) for k,d in [('TUOI_TOI_THIEU',15),('TUOI_TOI_DA',20),('SI_SO_TOI_DA',40)]]
    if not 0 < rules[0] <= rules[1] or rules[2] <= 0:
        raise RuntimeError('Quy dinh cu khong hop le.')
    # Nam hoc: chi suy ra khi da co du hai moc HK.
    with op.batch_alter_table('nam_hoc') as b:
        b.add_column(sa.Column('ngay_bat_dau',sa.Date()))
        b.add_column(sa.Column('ngay_ket_thuc',sa.Date()))
        b.create_check_constraint('ck_nam_hoc_dates','ngay_bat_dau <= ngay_ket_thuc')
    c.execute(sa.text('''UPDATE nam_hoc SET ngay_bat_dau=(SELECT min(ngay_bat_dau) FROM hoc_ky WHERE hoc_ky.ma_nam_hoc=nam_hoc.ma_nam_hoc), ngay_ket_thuc=(SELECT max(ngay_ket_thuc) FROM hoc_ky WHERE hoc_ky.ma_nam_hoc=nam_hoc.ma_nam_hoc) WHERE 2=(SELECT count(*) FROM hoc_ky WHERE hoc_ky.ma_nam_hoc=nam_hoc.ma_nam_hoc AND ngay_bat_dau IS NOT NULL AND ngay_ket_thuc IS NOT NULL AND ngay_bat_dau<=ngay_ket_thuc)'''))
    # Khoa rieng de co the quay lai lop cu, giu cac moc da luu.
    op.create_table('phan_lop_v2',sa.Column('ma_phan_lop',sa.Integer(),primary_key=True),sa.Column('ma_hs',sa.Integer(),sa.ForeignKey('hoc_sinh.ma_hs'),nullable=False),sa.Column('ma_lop',sa.Integer(),sa.ForeignKey('lop.ma_lop'),nullable=False),sa.Column('tu_ngay',sa.Date()),sa.Column('den_ngay',sa.Date()),sa.CheckConstraint('den_ngay IS NULL OR tu_ngay IS NULL OR den_ngay >= tu_ngay',name='ck_phan_lop_dates'))
    c.execute(sa.text('INSERT INTO phan_lop_v2(ma_hs,ma_lop,tu_ngay,den_ngay) SELECT ma_hs,ma_lop,tu_ngay,den_ngay FROM phan_lop'))
    op.drop_table('phan_lop'); op.rename_table('phan_lop_v2','phan_lop')
    op.create_table('yeu_cau_phan_lop',sa.Column('ma_yeu_cau',sa.String(36),primary_key=True),sa.Column('ma_nd',sa.Integer(),sa.ForeignKey('nguoi_dung.ma_nd'),nullable=False),sa.Column('noi_dung_hash',sa.String(64),nullable=False),sa.Column('so_hoc_sinh',sa.Integer(),nullable=False))
    op.add_column('hoc_sinh',sa.Column('ngay_tiep_nhan',sa.Date()))
    op.add_column('hoc_sinh',sa.Column('trang_thai',sa.String(20),nullable=False,server_default='CHO_PHAN_LOP'))
    c.execute(sa.text('UPDATE hoc_sinh SET ngay_tiep_nhan=(SELECT ngay_tiep_nhan FROM thong_tin_tiep_nhan t WHERE t.ma_hs=hoc_sinh.ma_hs)'))
    c.execute(sa.text("UPDATE hoc_sinh SET trang_thai='DANG_HOC' WHERE EXISTS(SELECT 1 FROM phan_lop p JOIN lop l ON l.ma_lop=p.ma_lop JOIN nam_hoc n ON n.ma_nam_hoc=l.ma_nam_hoc WHERE p.ma_hs=hoc_sinh.ma_hs AND (n.ngay_bat_dau IS NULL OR n.ngay_bat_dau<=date('now')) AND (n.ngay_ket_thuc IS NULL OR n.ngay_ket_thuc>=date('now')) AND (p.tu_ngay IS NULL OR p.tu_ngay<=date('now')) AND (p.den_ngay IS NULL OR p.den_ngay>=date('now')))"))
    with op.batch_alter_table('thong_tin_tiep_nhan') as b:
        b.add_column(sa.Column('ma_nam_hoc',sa.Integer()))
        b.add_column(sa.Column('ma_khoi',sa.Integer()))
        b.create_foreign_key('fk_tiep_nhan_nam','nam_hoc',['ma_nam_hoc'],['ma_nam_hoc'])
        b.create_foreign_key('fk_tiep_nhan_khoi','khoi_lop',['ma_khoi'],['ma_khoi'])
    op.create_table('ket_qua_nam_hoc',sa.Column('ma_ket_qua_nam_hoc',sa.Integer(),primary_key=True),sa.Column('ma_hs',sa.Integer(),sa.ForeignKey('hoc_sinh.ma_hs'),nullable=False),sa.Column('ma_nam_hoc',sa.Integer(),sa.ForeignKey('nam_hoc.ma_nam_hoc'),nullable=False),sa.Column('khoi_hoc',sa.Integer(),nullable=False),sa.Column('diem_tb_ca_nam',sa.Numeric(4,1)),sa.Column('ket_qua_ren_luyen',sa.String(10)),sa.Column('ket_qua_len_lop',sa.String(20),nullable=False),sa.UniqueConstraint('ma_hs','ma_nam_hoc',name='uq_kq_nam_hoc'))
    # Quy dinh cu duoc giu nguyen; moc dau la luc migration, khong gia lap lich su.
    op.create_table('lich_su_quy_dinh',sa.Column('ma_quy_dinh',sa.Integer(),primary_key=True),sa.Column('tuoi_toi_thieu',sa.Integer(),nullable=False),sa.Column('tuoi_toi_da',sa.Integer(),nullable=False),sa.Column('si_so_toi_da',sa.Integer(),nullable=False),sa.Column('hieu_luc_tu',sa.DateTime(),nullable=False),sa.Column('hieu_luc_den',sa.DateTime()),sa.Column('ma_nd',sa.Integer(),sa.ForeignKey('nguoi_dung.ma_nd')),sa.CheckConstraint('tuoi_toi_thieu > 0 AND tuoi_toi_da >= tuoi_toi_thieu AND si_so_toi_da > 0',name='ck_quy_dinh_values'))
    c.execute(sa.text('INSERT INTO lich_su_quy_dinh(tuoi_toi_thieu,tuoi_toi_da,si_so_toi_da,hieu_luc_tu) VALUES (:a,:b,:s,:t)'),dict(a=rules[0],b=rules[1],s=rules[2],t=datetime.now().isoformat(sep=' ')))
    # Giu ID phan cong dau tien; cap ID moi cho HK khac, cap nhat FK bang diem.
    op.create_table('phan_cong_v2',sa.Column('ma_phan_cong',sa.Integer(),primary_key=True),sa.Column('ma_nd',sa.Integer(),sa.ForeignKey('nguoi_dung.ma_nd'),nullable=False),sa.Column('ma_lop',sa.Integer(),sa.ForeignKey('lop.ma_lop'),nullable=False),sa.Column('ma_mon',sa.Integer(),sa.ForeignKey('mon_hoc.ma_mon'),nullable=False),sa.Column('ma_hk',sa.Integer(),sa.ForeignKey('hoc_ky.ma_hk'),nullable=False),sa.Column('ma_ap_dung',sa.Integer(),sa.ForeignKey('khoi_mon_hoc.ma_ap_dung'),nullable=False),sa.UniqueConstraint('ma_lop','ma_mon','ma_hk',name='uq_phan_cong_lop_mon_hk'))
    next_id=max([p['ma_phan_cong'] for p,_,_ in assignments],default=0)+1
    for p,semesters,link in assignments:
        for i,hk in enumerate(semesters):
            new_id=p['ma_phan_cong'] if i==0 else next_id
            next_id+=int(i>0)
            c.execute(sa.text('INSERT INTO phan_cong_v2 VALUES (:id,:u,:l,:m,:h,:a)'),dict(id=new_id,u=p['ma_nd'],l=p['ma_lop'],m=p['ma_mon'],h=hk,a=link))
            if i:
                c.execute(sa.text('UPDATE bang_diem SET ma_phan_cong=:n WHERE ma_phan_cong=:o AND ma_hk=:h'),dict(n=new_id,o=p['ma_phan_cong'],h=hk))
    op.drop_table('phan_cong_giang_day'); op.rename_table('phan_cong_v2','phan_cong_giang_day')
    op.add_column('bang_diem',sa.Column('phien_ban',sa.Integer(),nullable=False,server_default='1'))
    op.create_table('lich_su_khoa_bang_diem',sa.Column('ma_lich_su',sa.Integer(),primary_key=True),sa.Column('ma_bang_diem',sa.Integer(),sa.ForeignKey('bang_diem.ma_bang_diem'),nullable=False),sa.Column('ma_nd',sa.Integer(),sa.ForeignKey('nguoi_dung.ma_nd'),nullable=False),sa.Column('trang_thai',sa.String(10),nullable=False),sa.Column('thoi_diem',sa.DateTime(),nullable=False,server_default=sa.func.current_timestamp()))
    c.execute(sa.text('INSERT INTO lich_su_khoa_bang_diem(ma_bang_diem,ma_nd,trang_thai,thoi_diem) SELECT ma_bang_diem,ma_nd_cap_nhat_trang_thai,trang_thai_khoa,thoi_diem_cap_nhat_trang_thai FROM bang_diem WHERE ma_nd_cap_nhat_trang_thai IS NOT NULL AND thoi_diem_cap_nhat_trang_thai IS NOT NULL'))
    if c.exec_driver_sql('PRAGMA foreign_key_check').fetchall():
        raise RuntimeError('Khoa ngoai sai sau migration; khoi phuc ban sao.')


def downgrade():
    raise RuntimeError('Khong downgrade mat lich su; khoi phuc ban sao truoc migration.')
