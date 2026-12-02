
from app.extensions import db


class CotDiem(db.Model):
    __tablename__ = "cot_diem"
    bang_diem = db.relationship('BangDiem', back_populates='cot_diems')
    diems = db.relationship('Diem', back_populates='cot_diem')

    @property
    def loai_danh_gia(self):
        from app.models.enums import LOAI_DIEM
        return LOAI_DIEM[self.loai_diem]

    ma_cot_diem = db.Column(
        db.Integer, primary_key=True
    )

    ma_bang_diem = db.Column(
        db.Integer,
        db.ForeignKey("bang_diem.ma_bang_diem"),
        nullable=False
    )

    loai_diem = db.Column(
        db.String(10), nullable=False
    )

    lan_thu = db.Column(
        db.Integer, nullable=False
    )

    he_so = db.Column(
        db.Integer, nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "ma_bang_diem", "loai_diem", "lan_thu",
            name="uq_cot_diem_bang_loai_lan"
        ),
        db.CheckConstraint(
            "loai_diem IN ('15P', '1T', 'THI')",
            name="ck_cot_diem_loai"
        ),
        db.CheckConstraint(
            "(loai_diem = '15P' AND lan_thu BETWEEN 1 AND 5 AND he_so = 1) OR "
            "(loai_diem = '1T' AND lan_thu BETWEEN 1 AND 3 AND he_so = 2) OR "
            "(loai_diem = 'THI' AND lan_thu = 1 AND he_so = 3)",
            name="ck_cot_diem_lan_he_so"
        ),
    )
