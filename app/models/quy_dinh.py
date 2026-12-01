
from app.extensions import db


class QuyDinh(db.Model):
    __tablename__ = "quy_dinh"

    ten_quy_dinh = db.Column(
        db.String(50), primary_key=True
    )

    gia_tri = db.Column(
        db.String(100), nullable=False
    )
