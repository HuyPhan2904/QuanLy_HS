from sqlalchemy.orm import validates
from app.models.enums import KetQuaRenLuyen, KetQuaLenLop
from app.extensions import db


class KetQuaNamHoc(db.Model):
    __tablename__ = 'ket_qua_nam_hoc'
    hoc_sinh = db.relationship('HocSinh', back_populates='ket_qua_nam_hoc')
    nam_hoc = db.relationship('NamHoc', back_populates='ket_qua_nam_hoc')
    ma_ket_qua_nam_hoc = db.Column(db.Integer, primary_key=True)
    ma_hs = db.Column(db.Integer, db.ForeignKey('hoc_sinh.ma_hs'), nullable=False)
    ma_nam_hoc = db.Column(db.Integer, db.ForeignKey('nam_hoc.ma_nam_hoc'), nullable=False)
    khoi_hoc = db.Column(db.Integer, nullable=False)
    diem_tb_ca_nam = db.Column(db.Numeric(4,1))
    ket_qua_ren_luyen = db.Column(db.String(10))
    ket_qua_len_lop = db.Column(db.String(20), nullable=False, default='CHO_XET')
    __table_args__ = (db.UniqueConstraint('ma_hs', 'ma_nam_hoc', name='uq_kq_nam_hoc'),)

    @validates('ket_qua_ren_luyen', 'ket_qua_len_lop')
    def _kiem_tra_enum(self, key, value):
        types = {'ket_qua_ren_luyen': KetQuaRenLuyen, 'ket_qua_len_lop': KetQuaLenLop}
        return None if value is None else types[key](value).value
