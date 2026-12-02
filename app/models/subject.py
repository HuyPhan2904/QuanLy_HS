"""Model danh muc mon hoc va ap dung mon theo khoi, nam hoc (UC10)."""

from app.models.enums import TrangThaiApDung
from unicodedata import normalize

from sqlalchemy.orm import validates

from app.extensions import db



def chuan_hoa_ten_mon(ten_mon):
    """Bo khoang trang thua, giu cach viet ten de hien thi."""
    if not isinstance(ten_mon, str):
        raise ValueError("Tên môn học không hợp lệ.")
    ten_mon = normalize("NFC", " ".join(ten_mon.split()))
    if not ten_mon or len(ten_mon) > 100:
        raise ValueError("Tên môn học phải có từ 1 đến 100 ký tự.")
    return ten_mon


def khoa_ten_mon(ten_mon):
    """BR-11: so sanh ten khong phan biet hoa thuong, ke ca tieng Viet."""
    return normalize("NFC", chuan_hoa_ten_mon(ten_mon).casefold())


class MonHoc(db.Model):
    __tablename__ = "mon_hoc"

    ma_mon = db.Column(db.Integer, primary_key=True)
    ten_mon = db.Column(db.String(100), unique=True, nullable=False)

    # Khoa so sanh ten va phien ban la cot ky thuat phuc vu BR-11 va UC10.
    ten_mon_chuan = db.Column(db.String(300), nullable=False)
    phien_ban = db.Column(db.Integer, nullable=False, default=1)

    __mapper_args__ = {"version_id_col": phien_ban}
    __table_args__ = (
        db.Index("uq_mon_hoc_ten_mon_chuan", "ten_mon_chuan", unique=True),
    )

    khoi_mon_hoc = db.relationship("KhoiMonHoc", back_populates="mon_hoc")

    @validates("ten_mon")
    def _kiem_tra_ten_mon(self, key, value):
        ten_mon = chuan_hoa_ten_mon(value)
        self.ten_mon_chuan = khoa_ten_mon(ten_mon)
        return ten_mon

    def cap_nhat_ten(self, ten_moi):
        """Cap nhat ten dung chung, khong thay doi ma mon."""
        self.ten_mon = ten_moi

    def __str__(self):
        return self.ten_mon


class KhoiMonHoc(db.Model):
    __tablename__ = "khoi_mon_hoc"
    phan_cong_giang_day = db.relationship('PhanCongGiangDay', back_populates='khoi_mon_hoc')

    ma_ap_dung = db.Column(db.Integer, primary_key=True)
    ma_khoi = db.Column(
        db.Integer, db.ForeignKey("khoi_lop.ma_khoi"), nullable=False
    )
    ma_mon = db.Column(
        db.Integer, db.ForeignKey("mon_hoc.ma_mon"), nullable=False
    )
    ma_nam_hoc = db.Column(
        db.Integer, db.ForeignKey("nam_hoc.ma_nam_hoc"), nullable=False
    )
    trang_thai = db.Column(
        db.String(20), nullable=False,
        default=TrangThaiApDung.DANG_AP_DUNG.value
    )
    phien_ban = db.Column(db.Integer, nullable=False, default=1)

    __mapper_args__ = {"version_id_col": phien_ban}
    __table_args__ = (
        db.UniqueConstraint(
            "ma_mon", "ma_khoi", "ma_nam_hoc", name="uq_mon_khoi_nam_hoc"
        ),
        db.CheckConstraint(
            "trang_thai IN ('DANG_AP_DUNG', 'NGUNG_AP_DUNG')",
            name="ck_khoi_mon_hoc_trang_thai"
        ),
    )

    mon_hoc = db.relationship("MonHoc", back_populates="khoi_mon_hoc")
    khoi_lop = db.relationship("KhoiLop")
    nam_hoc = db.relationship("NamHoc")

    def ap_dung(self):
        """Ap dung lai lien ket cu sau khi Service kiem tra dieu kien."""
        self.trang_thai = TrangThaiApDung.DANG_AP_DUNG.value

    def ngung_ap_dung(self):
        """BR-11: go mon bang cach doi trang thai, khong xoa lien ket."""
        self.trang_thai = TrangThaiApDung.NGUNG_AP_DUNG.value
