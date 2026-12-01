
from app.extensions import db


class LichSuDiem(db.Model):
    __tablename__ = "lich_su_diem"

    ma_lich_su = db.Column(
        db.Integer, primary_key=True
    )

    ma_diem = db.Column(
        db.Integer,
        db.ForeignKey("diem.ma_diem"),
        nullable=False
    )

    ma_nd = db.Column(
        db.Integer,
        db.ForeignKey("nguoi_dung.ma_nd"),
        nullable=False
    )

    diem_cu = db.Column(db.Numeric(4, 2))
    diem_moi = db.Column(db.Numeric(4, 2))

    thay_doi_luc = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp()
    )
