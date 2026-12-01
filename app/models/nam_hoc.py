
from app.extensions import db


class NamHoc(db.Model):
    __tablename__ = "nam_hoc"

    ma_nam_hoc = db.Column(db.Integer, primary_key=True)
    ten_nam_hoc = db.Column(
        db.String(20), unique=True, nullable=False
    )
