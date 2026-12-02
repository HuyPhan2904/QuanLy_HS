from app.extensions import db


class HocSinh(db.Model):
    __tablename__ = 'hoc_sinh'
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
