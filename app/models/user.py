"""Model tai khoan, vai tro va trang thai tai khoan (UC01, UC02, UC14, UC15)."""

from enum import Enum

from flask_login import UserMixin, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class TrangThaiTaiKhoan(str, Enum):
    HOAT_DONG = "HOAT_DONG"
    TAM_KHOA = "TAM_KHOA"
    DA_KHOA = "DA_KHOA"


# Bang lien ket N-N; giu ma_nd de tuong thich khoa ngoai hien tai.
nguoi_dung_vai_tro = db.Table(
    "nguoi_dung_vai_tro",
    db.Column("ma_nd", db.Integer, db.ForeignKey("nguoi_dung.ma_nd"),
              primary_key=True),
    db.Column("ma_vai_tro", db.Integer, db.ForeignKey("vai_tro.ma_vai_tro"),
              primary_key=True),
)


class VaiTro(db.Model):
    __tablename__ = "vai_tro"

    ma_vai_tro = db.Column(db.Integer, primary_key=True)
    ten_vai_tro = db.Column(db.String(20), unique=True, nullable=False)

    nguoi_dung = db.relationship(
        "NguoiDung", secondary=nguoi_dung_vai_tro, back_populates="vai_tros"
    )

    def __str__(self):
        return self.ten_vai_tro


class NguoiDung(UserMixin, db.Model):
    __tablename__ = "nguoi_dung"

    ma_nd = db.Column(db.Integer, primary_key=True)
    ten_dang_nhap = db.Column(db.String(50), unique=True, nullable=False)
    mat_khau_hash = db.Column(db.String(255), nullable=False)
    ho_ten = db.Column(db.String(100), nullable=False)
    trang_thai = db.Column(
        db.String(20), nullable=False,
        default=TrangThaiTaiKhoan.HOAT_DONG.value,
        server_default=TrangThaiTaiKhoan.HOAT_DONG.value
    )

    __table_args__ = (
        db.CheckConstraint(
            "trang_thai IN ('HOAT_DONG', 'TAM_KHOA', 'DA_KHOA')",
            name="ck_nguoi_dung_trang_thai"
        ),
    )

    vai_tros = db.relationship(
        "VaiTro", secondary=nguoi_dung_vai_tro, back_populates="nguoi_dung"
    )

    def get_id(self):
        return str(self.ma_nd)

    @property
    def is_active(self):
        return self.trang_thai == TrangThaiTaiKhoan.HOAT_DONG.value

    def has_role(self, ten_vai_tro):
        return any(v.ten_vai_tro == ten_vai_tro for v in self.vai_tros)

    @property
    def vai_tro(self):
        """Tuong thich code cu: current_user.vai_tro == 'ADMIN'.

        Nguon du lieu chinh la vai_tros; khong luu vai_tro thu hai trong DB.
        """
        for ten in ("ADMIN", "GIAO_VIEN", "GIAO_VU"):
            if self.has_role(ten):
                return ten
        return None

    @vai_tro.setter
    def vai_tro(self, ten_vai_tro):
        """Ho tro khoi tao tai khoan mot vai tro theo code cu.

        Chi dung cho tai khoan moi; UC15 cap nhat danh sach vai_tros.
        """
        if self.ma_nd is not None:
            raise ValueError("Hãy cập nhật danh sách vai_tros để phân quyền.")
        role = VaiTro.query.filter_by(ten_vai_tro=ten_vai_tro).first()
        if role is None:
            raise ValueError("Vai trò chưa được thiết lập.")
        self.vai_tros = [role]

    def set_password(self, mat_khau):
        if not isinstance(mat_khau, str) or not mat_khau:
            raise ValueError("Mật khẩu không được để trống.")
        self.mat_khau_hash = generate_password_hash(mat_khau)

    def check_password(self, mat_khau):
        return bool(
            self.mat_khau_hash and isinstance(mat_khau, str)
            and check_password_hash(self.mat_khau_hash, mat_khau)
        )

    def dang_nhap(self, mat_khau):
        """Goi trong Flask request sau khi DAO tim thay tai khoan."""
        if not self.is_active or not self.check_password(mat_khau):
            return False
        return login_user(self)

    def dang_xuat(self):
        logout_user()

    def __str__(self):
        return self.ho_ten
