"""Nạp dữ liệu mẫu để chạy thử. Chạy: python seed.py"""

from datetime import date

from app import create_app
from app.extensions import db
from app.models import HocSinh, KhoiLop, NamHoc, QuyDinh

app = create_app()

with app.app_context():
    if NamHoc.query.first():
        print("Đã có dữ liệu, bỏ qua.")
    else:
        db.session.add(NamHoc(ten_nam_hoc="2026-2027"))
        db.session.add_all([KhoiLop(ten_khoi=k) for k in ("10", "11", "12")])
        db.session.add_all([
            QuyDinh(ten_quy_dinh="TUOI_TOI_THIEU", gia_tri="15"),
            QuyDinh(ten_quy_dinh="TUOI_TOI_DA", gia_tri="20"),
            QuyDinh(ten_quy_dinh="SI_SO_TOI_DA", gia_tri="40"),
        ])
        # Một vài học sinh để thử xếp lớp (sinh năm 2010 -> 16 tuổi)
        names = ["Nguyễn Văn An", "Trần Thị Bình", "Lê Hoàng Cường",
                 "Phạm Thu Dung", "Võ Minh Đức", "Đặng Ngọc Hà"]
        for i, name in enumerate(names, start=1):
            db.session.add(HocSinh(
                ho_ten=name,
                gioi_tinh="Nữ" if "Thị" in name or "Thu" in name or "Ngọc" in name else "Nam",
                ngay_sinh=date(2010, i, 10),
                dia_chi="TP. Hồ Chí Minh",
            ))
        db.session.commit()
        print("Đã nạp dữ liệu mẫu.")