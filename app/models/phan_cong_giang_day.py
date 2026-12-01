
from app.extensions import db


class PhanCongGiangDay(db.Model):
    __tablename__ = "phan_cong_giang_day"

    ma_phan_cong = db.Column(
        db.Integer, primary_key=True
    )

    ma_nd = db.Column(
        db.Integer,
        db.ForeignKey("nguoi_dung.ma_nd"),
        nullable=False
    )

    ma_lop = db.Column(
        db.Integer,
        db.ForeignKey("lop.ma_lop"),
        nullable=False
    )

    ma_mon = db.Column(
        db.Integer,
        db.ForeignKey("mon_hoc.ma_mon"),
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "ma_lop", "ma_mon",
            name="uq_phan_cong_lop_mon"
        ),
    )
