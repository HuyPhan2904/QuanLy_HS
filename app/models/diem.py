
from app.extensions import db


class Diem(db.Model):
    __tablename__ = "diem"
    ma_nd = db.Column(db.Integer, db.ForeignKey('nguoi_dung.ma_nd'))
    nguoi_nhap = db.relationship('NguoiDung', back_populates='diem_da_nhap')
    cot_diem = db.relationship('CotDiem', back_populates='diems')
    hoc_sinh = db.relationship('HocSinh', back_populates='diems')

    def kiem_tra_hop_le(self):
        from decimal import Decimal, InvalidOperation
        try:
            v = Decimal(str(self.gia_tri))
            return v.is_finite() and 0 <= v <= 10 and v == v.quantize(Decimal('0.1'))
        except (InvalidOperation, ValueError, TypeError):
            return False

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



