from app.extensions import db


class PhanCongGiangDay(db.Model):
    __tablename__ = 'phan_cong_giang_day'
    giao_vien = db.relationship('NguoiDung', back_populates='phan_cong_giang_day')
    lop = db.relationship('Lop', back_populates='phan_cong_giang_day')
    hoc_ky = db.relationship('HocKy', back_populates='phan_cong_giang_day')
    khoi_mon_hoc = db.relationship('KhoiMonHoc', back_populates='phan_cong_giang_day')
    bang_diem = db.relationship('BangDiem', back_populates='phan_cong_giang_day', uselist=False)
    ma_phan_cong = db.Column(db.Integer, primary_key=True)
    ma_nd = db.Column(db.Integer, db.ForeignKey('nguoi_dung.ma_nd'), nullable=False)
    ma_lop = db.Column(db.Integer, db.ForeignKey('lop.ma_lop'), nullable=False)
    # Giu ma_mon cho join cua cac module hien co, Service kiem tra voi ma_ap_dung.
    ma_mon = db.Column(db.Integer, db.ForeignKey('mon_hoc.ma_mon'), nullable=False)
    ma_hk = db.Column(db.Integer, db.ForeignKey('hoc_ky.ma_hk'), nullable=False)
    ma_ap_dung = db.Column(db.Integer, db.ForeignKey('khoi_mon_hoc.ma_ap_dung'), nullable=False)
    __table_args__ = (db.UniqueConstraint('ma_lop', 'ma_mon', 'ma_hk', name='uq_phan_cong_lop_mon_hk'),)
