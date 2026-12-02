from sqlalchemy.orm import validates
from app.models.enums import LoaiTiepNhan, PhuongThucTuyenSinh
from app.extensions import db


class ThongTinTiepNhan(db.Model):
    __tablename__ = 'thong_tin_tiep_nhan'
    nam_hoc = db.relationship('NamHoc', back_populates='thong_tin_tiep_nhan')
    khoi_lop = db.relationship('KhoiLop', back_populates='thong_tin_tiep_nhan')
    ma_thong_tin_ts = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ma_hs = db.Column(db.Integer, db.ForeignKey('hoc_sinh.ma_hs', ondelete='CASCADE'), nullable=False, unique=True)
    loai_tiep_nhan = db.Column(db.Integer, nullable=False)
    phuong_thuc = db.Column(db.String(30))
    diem_xet_tuyen = db.Column(db.Numeric(4,1))
    truong_cu = db.Column(db.String(150))
    ngay_tiep_nhan = db.Column(db.Date, nullable=False)
    ma_nam_hoc = db.Column(db.Integer, db.ForeignKey('nam_hoc.ma_nam_hoc'))
    ma_khoi = db.Column(db.Integer, db.ForeignKey('khoi_lop.ma_khoi'))
    hoc_sinh = db.relationship('HocSinh', back_populates='thong_tin_tiep_nhan')
    __table_args__ = (db.CheckConstraint('loai_tiep_nhan IN (1, 2)', name='ck_tiep_nhan_loai'), db.CheckConstraint('diem_xet_tuyen IS NULL OR (diem_xet_tuyen >= 0 AND diem_xet_tuyen <= 10)', name='ck_tiep_nhan_diem'))

    @validates('loai_tiep_nhan', 'phuong_thuc')
    def _kiem_tra_enum(self, key, value):
        types = {'loai_tiep_nhan': LoaiTiepNhan, 'phuong_thuc': PhuongThucTuyenSinh}
        return None if value is None else types[key](value).value
