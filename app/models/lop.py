
from app.extensions import db


class KhoiLop(db.Model):
    __tablename__ = "khoi_lop"

    ma_khoi = db.Column(db.Integer, primary_key=True)
    ten_khoi = db.Column(
        db.String(10), unique=True, nullable=False
    )


class Lop(db.Model):
    __tablename__ = "lop"

    ma_lop = db.Column(db.Integer, primary_key=True)
    ten_lop = db.Column(db.String(30), nullable=False)

    ma_khoi = db.Column(
        db.Integer,
        db.ForeignKey("khoi_lop.ma_khoi"),
        nullable=False
    )

    ma_nam_hoc = db.Column(
        db.Integer,
        db.ForeignKey("nam_hoc.ma_nam_hoc"),
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "ten_lop", "ma_nam_hoc",
            name="uq_lop_ten_nam_hoc"
        ),
    )


class PhanLop(db.Model):
    __tablename__ = "phan_lop"

    ma_hs = db.Column(
        db.Integer,
        db.ForeignKey("hoc_sinh.ma_hs"),
        primary_key=True
    )

    ma_lop = db.Column(
        db.Integer,
        db.ForeignKey("lop.ma_lop"),
        primary_key=True
    )
