
from app.extensions import db


class Diem(db.Model):
    __tablename__ = "diem"

    ma_diem = db.Column(
        db.Integer, primary_key=True
    )

    ma_cot_diem = db.Column(
        db.Integer,
        db.ForeignKey("cot_diem.ma_cot_diem"),
        nullable=False
    )

    ma_hs = db.Column(
        db.Integer,
        db.ForeignKey("hoc_sinh.ma_hs"),
        nullable=False
    )

    gia_tri = db.Column(
        db.Numeric(4, 2), nullable=False
    )

    nhap_luc = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp()
    )

    __table_args__ = (
        db.UniqueConstraint(
            "ma_cot_diem", "ma_hs",
            name="uq_diem_cot_hoc_sinh"
        ),
        db.CheckConstraint(
            "gia_tri >= 0 AND gia_tri <= 10",
            name="ck_diem_gia_tri"
        ),
    )



