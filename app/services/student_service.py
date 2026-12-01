from datetime import date
from decimal import Decimal, InvalidOperation
from app.extensions import db
from app.models.hoc_sinh import HocSinh
from app.models.thong_tin_tiep_nhan import ThongTinTiepNhan

class StudentService:
    @staticmethod
    def _age(birth, on): return on.year-birth.year-((on.month,on.day)<(birth.month,birth.day))
    @classmethod
    def receive(cls, data):
        for key in ('ho_ten','gioi_tinh','ngay_sinh','dia_chi'):
            if not data.get(key): raise ValueError('Vui long nhap day du thong tin bat buoc.')
        try:
            birth=date.fromisoformat(data['ngay_sinh']); received=date.fromisoformat(data.get('ngay_tiep_nhan') or date.today().isoformat())
        except ValueError as exc: raise ValueError('Ngay sinh/ngay tiep nhan khong hop le.') from exc
        if not 15 <= cls._age(birth,received) <= 20: raise ValueError('Do tuoi tiep nhan phai tu 15 den 20 theo BR-01.')
        gender=data['gioi_tinh'].upper()
        if gender not in ('NAM','NU','KHAC'): raise ValueError('Gioi tinh khong hop le.')
        kind=int(data.get('loai_tiep_nhan') or 1)
        if kind not in (1,2): raise ValueError('Loai tiep nhan khong hop le.')
        score=None
        if data.get('diem_xet_tuyen'):
            try: score=Decimal(data['diem_xet_tuyen'])
            except InvalidOperation as exc: raise ValueError('Diem xet tuyen khong hop le.') from exc
            if not 0 <= score <= 10: raise ValueError('Diem xet tuyen phai tu 0 den 10.')
        if kind==2 and not data.get('truong_cu'): raise ValueError('Hoc sinh chuyen truong phai khai bao truong cu.')
        s=HocSinh(ho_ten=data['ho_ten'].strip(),gioi_tinh=gender,ngay_sinh=birth,dia_chi=data['dia_chi'].strip(),so_dien_thoai=(data.get('so_dien_thoai') or '').strip() or None,email=(data.get('email') or '').strip() or None,ngay_tiep_nhan=received,trang_thai='CHO_PHAN_LOP')
        s.thong_tin_tiep_nhan=ThongTinTiepNhan(loai_tiep_nhan=kind,phuong_thuc=data.get('phuong_thuc') or None,diem_xet_tuyen=score,truong_cu=data.get('truong_cu') or None,ngay_tiep_nhan=received)
        try: db.session.add(s); db.session.commit()
        except Exception: db.session.rollback(); raise
        return s