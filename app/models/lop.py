from app.extensions import db


class KhoiLop(db.Model):
    __tablename__ = 'khoi_lop'
    ma_khoi = db.Column(db.Integer, primary_key=True)
    ten_khoi = db.Column(db.String(10), unique=True, nullable=False)


class Lop(db.Model):
    __tablename__ = 'lop'
    ma_lop = db.Column(db.Integer, primary_key=True)
    ten_lop = db.Column(db.String(30), nullable=False)
    ma_khoi = db.Column(db.Integer, db.ForeignKey('khoi_lop.ma_khoi'), nullable=False)
    ma_nam_hoc = db.Column(db.Integer, db.ForeignKey('nam_hoc.ma_nam_hoc'), nullable=False)
    __table_args__ = (db.UniqueConstraint('ten_lop', 'ma_nam_hoc', name='uq_lop_ten_nam_hoc'),)


class PhanLop(db.Model):
    __tablename__ = 'phan_lop'
    ma_phan_lop = db.Column(db.Integer, primary_key=True)
    ma_hs = db.Column(db.Integer, db.ForeignKey('hoc_sinh.ma_hs'), nullable=False)
    ma_lop = db.Column(db.Integer, db.ForeignKey('lop.ma_lop'), nullable=False)
    # Khoang ngay dong [tu_ngay, den_ngay]; null o du lieu cu la chua biet.
    tu_ngay = db.Column(db.Date)
    den_ngay = db.Column(db.Date)
    __table_args__ = (db.CheckConstraint('den_ngay IS NULL OR tu_ngay IS NULL OR den_ngay >= tu_ngay', name='ck_phan_lop_dates'),)


class YeuCauPhanLop(db.Model):
    __tablename__ = 'yeu_cau_phan_lop'
    ma_yeu_cau = db.Column(db.String(36), primary_key=True)
    ma_nd = db.Column(db.Integer, db.ForeignKey('nguoi_dung.ma_nd'), nullable=False)
    noi_dung_hash = db.Column(db.String(64), nullable=False)
    so_hoc_sinh = db.Column(db.Integer, nullable=False)
