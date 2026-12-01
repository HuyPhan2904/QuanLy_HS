
from app.extensions import db


class MonHoc(db.Model):
    __tablename__ = "mon_hoc"

    ma_mon = db.Column(db.Integer, primary_key=True)
    ten_mon = db.Column(
        db.String(100), unique=True, nullable=False
    )


class KhoiMonHoc(db.Model):
    __tablename__ = "khoi_mon_hoc"

    ma_khoi = db.Column(
        db.Integer,
        db.ForeignKey("khoi_lop.ma_khoi"),
        primary_key=True
    )

    ma_mon = db.Column(
        db.Integer,
        db.ForeignKey("mon_hoc.ma_mon"),
        primary_key=True
    )
