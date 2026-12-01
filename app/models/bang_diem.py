
from app.extensions import db


class BangDiem(db.Model):
    __tablename__ = "bang_diem"

    ma_bang_diem = db.Column(
        db.Integer, primary_key=True
    )

    ma_phan_cong = db.Column(
        db.Integer,
        db.ForeignKey(
            "phan_cong_giang_day.ma_phan_cong"
        ),
        nullable=False
    )

    ma_hk = db.Column(
        db.Integer,
        db.ForeignKey("hoc_ky.ma_hk"),
        nullable=False
    )

    trang_thai_luu = db.Column(
        db.String(20), nullable=False, default="TAM"
    )

    trang_thai_khoa = db.Column(
        db.String(10), nullable=False, default="MO"
    )

    tao_luc = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp()
    )

    thoi_diem_cap_nhat_trang_thai = db.Column(
        db.DateTime
    )

    __table_args__ = (
        db.UniqueConstraint(
            "ma_phan_cong", "ma_hk",
            name="uq_bang_diem_phan_cong_hoc_ky"
        ),
        db.CheckConstraint(
            "trang_thai_luu IN ('TAM', 'CHINH_THUC')",
            name="ck_bang_diem_trang_thai_luu"
        ),
        db.CheckConstraint(
            "trang_thai_khoa IN ('MO', 'KHOA')",
            name="ck_bang_diem_trang_thai_khoa"
        ),
    )
