from app.extensions import db


class QuyDinh(db.Model):
    __tablename__ = 'quy_dinh'
    ma_quy_dinh = db.Column(db.Integer, primary_key=True)
    tuoi_toi_thieu = db.Column(db.Integer, nullable=False)
    tuoi_toi_da = db.Column(db.Integer, nullable=False)
    si_so_toi_da = db.Column(db.Integer, nullable=False)
    hieu_luc_tu = db.Column(db.DateTime, nullable=False)
    hieu_luc_den = db.Column(db.DateTime)
    ma_nd = db.Column(db.Integer, db.ForeignKey('nguoi_dung.ma_nd'))
    __table_args__ = (db.CheckConstraint('tuoi_toi_thieu > 0 AND tuoi_toi_da >= tuoi_toi_thieu AND si_so_toi_da > 0', name='ck_quy_dinh_values'),)

    nguoi_cap_nhat = db.relationship('NguoiDung', back_populates='quy_dinh_da_cap_nhat')

    def cap_nhat(self, values, moment, actor):
        """Kết thúc bản hiện hành, trả phiên bản mới; Service quản lý giao dịch."""
        if moment <= self.hieu_luc_tu:
            raise ValueError('Mốc hiệu lực mới phải sau mốc cũ.')
        self.hieu_luc_den = moment
        return QuyDinh(**values, hieu_luc_tu=moment, ma_nd=actor)
