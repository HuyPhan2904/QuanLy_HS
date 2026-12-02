from app.extensions import db


class NamHoc(db.Model):
    __tablename__ = 'nam_hoc'
    hoc_kys = db.relationship('HocKy', back_populates='nam_hoc')
    lops = db.relationship('Lop', back_populates='nam_hoc')
    ket_qua_nam_hoc = db.relationship('KetQuaNamHoc', back_populates='nam_hoc')
    thong_tin_tiep_nhan = db.relationship('ThongTinTiepNhan', back_populates='nam_hoc')
    ma_nam_hoc = db.Column(db.Integer, primary_key=True)
    ten_nam_hoc = db.Column(db.String(20), unique=True, nullable=False)
    # Du lieu cu chua co ngay: can ADMIN thiet lap, khong tu suy dien.
    ngay_bat_dau = db.Column(db.Date)
    ngay_ket_thuc = db.Column(db.Date)
    __table_args__ = (db.CheckConstraint('ngay_bat_dau <= ngay_ket_thuc', name='ck_nam_hoc_dates'),)
