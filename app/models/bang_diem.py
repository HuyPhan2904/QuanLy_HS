from app.extensions import db


class BangDiem(db.Model):
    __tablename__ = 'bang_diem'
    phan_cong_giang_day = db.relationship('PhanCongGiangDay', back_populates='bang_diem')
    nguoi_cap_nhat = db.relationship('NguoiDung', back_populates='bang_diem_da_cap_nhat')
    cot_diems = db.relationship('CotDiem', back_populates='bang_diem')
    ket_qua_mon_hoc = db.relationship('KetQuaMonHoc', back_populates='bang_diem')

    @property
    def trang_thai(self):
        from app.models.enums import TRANG_THAI_BANG_DIEM
        return TRANG_THAI_BANG_DIEM[self.trang_thai_khoa]

    def khoa(self):
        self.trang_thai_khoa = 'KHOA'

    def mo_khoa(self):
        self.trang_thai_khoa = 'MO'
    ma_bang_diem = db.Column(db.Integer, primary_key=True)
    ma_phan_cong = db.Column(db.Integer, db.ForeignKey('phan_cong_giang_day.ma_phan_cong'), nullable=False)
    ma_hk = db.Column(db.Integer, db.ForeignKey('hoc_ky.ma_hk'), nullable=False)
    trang_thai_luu = db.Column(db.String(20), nullable=False, default='TAM')
    trang_thai_khoa = db.Column(db.String(10), nullable=False, default='MO')
    tao_luc = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    thoi_diem_cap_nhat_trang_thai = db.Column(db.DateTime)
    ma_nd_cap_nhat_trang_thai = db.Column(db.Integer, db.ForeignKey('nguoi_dung.ma_nd'))
    phien_ban = db.Column(db.Integer, nullable=False, default=1, server_default='1')
    __mapper_args__ = {'version_id_col': phien_ban}
    __table_args__ = (db.UniqueConstraint('ma_phan_cong', 'ma_hk', name='uq_bang_diem_phan_cong_hoc_ky'), db.CheckConstraint("trang_thai_luu IN ('TAM', 'CHINH_THUC')", name='ck_bang_diem_trang_thai_luu'), db.CheckConstraint("trang_thai_khoa IN ('MO', 'KHOA')", name='ck_bang_diem_trang_thai_khoa'))


class LichSuKhoaBangDiem(db.Model):
    __tablename__ = 'lich_su_khoa_bang_diem'
    ma_lich_su = db.Column(db.Integer, primary_key=True)
    ma_bang_diem = db.Column(db.Integer, db.ForeignKey('bang_diem.ma_bang_diem'), nullable=False)
    ma_nd = db.Column(db.Integer, db.ForeignKey('nguoi_dung.ma_nd'), nullable=False)
    trang_thai = db.Column(db.String(10), nullable=False)
    thoi_diem = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())


class YeuCauLuuDiem(db.Model):
    """Biên nhận giao dịch lưu điểm để tra cứu khi mất kết nối."""
    __tablename__ = 'yeu_cau_luu_diem'
    ma_yeu_cau = db.Column(db.String(36), primary_key=True)
    ma_nd = db.Column(db.Integer, db.ForeignKey('nguoi_dung.ma_nd'), nullable=False)
    ma_bang_diem = db.Column(db.Integer, db.ForeignKey('bang_diem.ma_bang_diem'), nullable=False)
    noi_dung_hash = db.Column(db.String(64), nullable=False)
    phien_ban = db.Column(db.Integer, nullable=False)
    trang_thai_luu = db.Column(db.String(20), nullable=False)
