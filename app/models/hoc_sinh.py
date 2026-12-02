from sqlalchemy.orm import validates
from app.models.enums import GioiTinh, TrangThaiHocSinh
from app.extensions import db


class HocSinh(db.Model):
    __tablename__ = 'hoc_sinh'
    phan_lops = db.relationship('PhanLop', back_populates='hoc_sinh')
    diems = db.relationship('Diem', back_populates='hoc_sinh')
    ket_qua_mon_hoc = db.relationship('KetQuaMonHoc', back_populates='hoc_sinh')
    ket_qua_nam_hoc = db.relationship('KetQuaNamHoc', back_populates='hoc_sinh')

    def kiem_tra_tuoi(self, tuoi_toi_thieu, tuoi_toi_da, on=None):
        on = on or self.ngay_tiep_nhan
        if not self.ngay_sinh or not on or self.ngay_sinh > on:
            return False
        age = on.year - self.ngay_sinh.year - ((on.month, on.day) < (self.ngay_sinh.month, self.ngay_sinh.day))
        return tuoi_toi_thieu <= age <= tuoi_toi_da
    ma_hs = db.Column(db.Integer, primary_key=True)
    ho_ten = db.Column(db.String(100), nullable=False)
    gioi_tinh = db.Column(db.String(10))
    ngay_sinh = db.Column(db.Date)
    dia_chi = db.Column(db.String(255))
    so_dien_thoai = db.Column(db.String(15))
    email = db.Column(db.String(100))
    ngay_tiep_nhan = db.Column(db.Date)
    trang_thai = db.Column(db.String(20), nullable=False, default='CHO_PHAN_LOP', server_default='CHO_PHAN_LOP')
    thong_tin_tiep_nhan = db.relationship('ThongTinTiepNhan', back_populates='hoc_sinh', uselist=False, cascade='all, delete-orphan')

    @validates('gioi_tinh', 'trang_thai')
    def _kiem_tra_enum(self, key, value):
        types = {'gioi_tinh': GioiTinh, 'trang_thai': TrangThaiHocSinh}
        return None if value is None else types[key](value).value
