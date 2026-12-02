
from flask_login import UserMixin
from app.extensions import db


class NguoiDung(UserMixin, db.Model):
    __tablename__ = "nguoi_dung"

    def get_id(self):
        return str(self.ma_nd)

    ma_nd = db.Column(db.Integer, primary_key=True)
    ten_dang_nhap = db.Column(
        db.String(50), unique=True, nullable=False
    )
    mat_khau_hash = db.Column(db.String(255), nullable=False)
    ho_ten = db.Column(db.String(100), nullable=False)
    vai_tro = db.Column(db.String(20), nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "vai_tro IN ('ADMIN', 'GIAO_VIEN')",
            name="ck_nguoi_dung_vai_tro"
        ),
    )
