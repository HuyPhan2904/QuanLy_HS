from app.extensions import db


class HocKy(db.Model):
    __tablename__ = "hoc_ky"
    nam_hoc = db.relationship('NamHoc', back_populates='hoc_kys')
    phan_cong_giang_day = db.relationship('PhanCongGiangDay', back_populates='hoc_ky')

    @property
    def so_hoc_ky(self):
        return {'HK1': 1, 'HK2': 2}[self.ten_hk]

    ma_hk = db.Column(db.Integer, primary_key=True)
    ma_nam_hoc = db.Column(
        db.Integer, db.ForeignKey("nam_hoc.ma_nam_hoc"), nullable=False
    )
    ten_hk = db.Column(db.String(10), nullable=False)
    # Phục vụ xác định mốc thống kê UC08.
    ngay_bat_dau = db.Column(db.Date)
    ngay_ket_thuc = db.Column(db.Date)

    __table_args__ = (
        db.UniqueConstraint("ma_nam_hoc", "ten_hk", name="uq_hoc_ky_nam_hoc"),
        db.CheckConstraint("ten_hk IN ('HK1', 'HK2')", name="ck_hoc_ky_ten"),
    )
