"""Kết quả môn học có định danh; điểm TB và đạt là thuộc tính dẫn xuất."""
from decimal import Decimal, ROUND_HALF_UP
from app.extensions import db


class KetQuaMonHoc(db.Model):
    __tablename__ = 'ket_qua_mon_hoc'

    ma_ket_qua = db.Column(db.Integer, primary_key=True)
    ma_bang_diem = db.Column(db.Integer, db.ForeignKey('bang_diem.ma_bang_diem'), nullable=False)
    ma_hs = db.Column(db.Integer, db.ForeignKey('hoc_sinh.ma_hs'), nullable=False)
    __table_args__ = (db.UniqueConstraint('ma_bang_diem', 'ma_hs', name='uq_ket_qua_mon_hoc'),)
    bang_diem = db.relationship('BangDiem', back_populates='ket_qua_mon_hoc')
    hoc_sinh = db.relationship('HocSinh', back_populates='ket_qua_mon_hoc')

    @staticmethod
    def tinh_trung_binh(cac_cot_va_diem):
        """Hệ số 1–2–3; không tính nếu thiếu hoặc sai cơ cấu/giá trị điểm."""
        limits = {'15P': (5, 1), '1T': (3, 2), 'THI': (1, 3)}
        counts = dict.fromkeys(limits, 0)
        seen = set()
        total, weights = Decimal(0), 0
        for column, score in cac_cot_va_diem:
            kind = column.loai_diem
            if kind not in limits or score is None:
                return None
            maximum, coefficient = limits[kind]
            key = (kind, column.lan_thu)
            if key in seen or not 1 <= column.lan_thu <= maximum or column.he_so != coefficient:
                return None
            seen.add(key)
            counts[kind] += 1
            value = Decimal(score.gia_tri)
            if not value.is_finite() or not 0 <= value <= 10 or value != value.quantize(Decimal('0.1')):
                return None
            total += value * coefficient
            weights += coefficient
        if any(not 1 <= counts[k] <= n for k, (n, _) in limits.items()):
            return None
        return (total / weights).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)

    def tinh_ket_qua(self):
        return self.tinh_trung_binh((c, next((d for d in c.diems if d.ma_hs == self.ma_hs), None))
                                   for c in self.bang_diem.cot_diems)

    @property
    def diem_trung_binh(self):
        return self.tinh_ket_qua()

    @property
    def dat(self):
        average = self.diem_trung_binh
        return average is not None and average >= Decimal('5.0')
