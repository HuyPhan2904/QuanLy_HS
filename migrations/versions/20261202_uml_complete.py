"""Bổ sung KetQuaMonHoc, người nhập điểm và hợp nhất QuyDinh.

Không thay đổi revision đã phát hành. Dữ liệu lịch sử không suy đoán.
"""
from alembic import op
import sqlalchemy as sa

revision = '20261202_uml_complete'
down_revision = '20261202_unified'
branch_labels = None
depends_on = None


def upgrade():
    c = op.get_bind()
    if c.exec_driver_sql('PRAGMA foreign_key_check').fetchall():
        raise RuntimeError('Database có khóa ngoại không hợp lệ; cần đối chiếu trước khi nâng cấp.')
    # Kiểm tra bản sao key-value có đúng là bản dư thừa trước khi bỏ bảng.
    keys = {'TUOI_TOI_THIEU': 'tuoi_toi_thieu', 'TUOI_TOI_DA': 'tuoi_toi_da', 'SI_SO_TOI_DA': 'si_so_toi_da'}
    active = c.execute(sa.text('SELECT * FROM lich_su_quy_dinh WHERE hieu_luc_den IS NULL')).mappings().all()
    if len(active) != 1:
        raise RuntimeError('Cần đúng một quy định đang hiệu lực trước khi hợp nhất.')
    for key, value in c.execute(sa.text('SELECT ten_quy_dinh, gia_tri FROM quy_dinh')):
        field = keys.get(key.upper())
        if field is None or str(active[0][field]) != str(value).strip():
            raise RuntimeError('Quy định legacy khác lịch sử; hãy đối chiếu, không tự xóa dữ liệu.')
    op.drop_table('quy_dinh')
    op.rename_table('lich_su_quy_dinh', 'quy_dinh')
    # Điểm cũ chỉ gán người nhập khi lịch sử điểm có bằng chứng.
    with op.batch_alter_table('diem') as b:
        b.add_column(sa.Column('ma_nd', sa.Integer(), nullable=True))
        b.create_foreign_key('fk_diem_nguoi_nhap', 'nguoi_dung', ['ma_nd'], ['ma_nd'])
    c.execute(sa.text('''UPDATE diem SET ma_nd=(SELECT ls.ma_nd FROM lich_su_diem ls
        WHERE ls.ma_diem=diem.ma_diem ORDER BY ls.thay_doi_luc DESC, ls.ma_lich_su DESC LIMIT 1)'''))
    # Chỉ lưu định danh kết quả; điểm trung bình/đạt được tính từ nguồn.
    op.create_table('ket_qua_mon_hoc',
        sa.Column('ma_ket_qua', sa.Integer(), primary_key=True),
        sa.Column('ma_bang_diem', sa.Integer(), sa.ForeignKey('bang_diem.ma_bang_diem'), nullable=False),
        sa.Column('ma_hs', sa.Integer(), sa.ForeignKey('hoc_sinh.ma_hs'), nullable=False),
        sa.UniqueConstraint('ma_bang_diem', 'ma_hs', name='uq_ket_qua_mon_hoc'))
    c.execute(sa.text('''INSERT INTO ket_qua_mon_hoc(ma_bang_diem,ma_hs)
        SELECT DISTINCT c.ma_bang_diem,d.ma_hs FROM diem d JOIN cot_diem c ON c.ma_cot_diem=d.ma_cot_diem'''))
    op.create_table('yeu_cau_luu_diem',
        sa.Column('ma_yeu_cau', sa.String(36), primary_key=True),
        sa.Column('ma_nd', sa.Integer(), sa.ForeignKey('nguoi_dung.ma_nd'), nullable=False),
        sa.Column('ma_bang_diem', sa.Integer(), sa.ForeignKey('bang_diem.ma_bang_diem'), nullable=False),
        sa.Column('noi_dung_hash', sa.String(64), nullable=False),
        sa.Column('phien_ban', sa.Integer(), nullable=False),
        sa.Column('trang_thai_luu', sa.String(20), nullable=False))
    with op.batch_alter_table('yeu_cau_phan_lop') as b:
        b.add_column(sa.Column('ma_nam_hoc', sa.Integer()))
        b.add_column(sa.Column('ma_khoi', sa.Integer()))
        b.add_column(sa.Column('ngay_hieu_luc', sa.Date()))
        b.create_foreign_key('fk_yeu_cau_phan_lop_nam', 'nam_hoc', ['ma_nam_hoc'], ['ma_nam_hoc'])
        b.create_foreign_key('fk_yeu_cau_phan_lop_khoi', 'khoi_lop', ['ma_khoi'], ['ma_khoi'])
    c.execute(sa.text("UPDATE hoc_sinh SET gioi_tinh='NAM' WHERE gioi_tinh='Nam'"))
    c.execute(sa.text("UPDATE hoc_sinh SET gioi_tinh='NU' WHERE gioi_tinh='Nữ'"))
    c.execute(sa.text("UPDATE hoc_sinh SET gioi_tinh='KHAC' WHERE gioi_tinh='Khác'"))
    if c.exec_driver_sql('PRAGMA foreign_key_check').fetchall():
        raise RuntimeError('Vi phạm khóa ngoại sau nâng cấp; khôi phục bản sao.')


def downgrade():
    raise RuntimeError('Không hạ cấp làm mất lịch sử; sử dụng bản sao trước migration.')
