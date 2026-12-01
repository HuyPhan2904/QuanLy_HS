from sqlalchemy import or_
from app.models.hoc_sinh import HocSinh

class StudentDAO:
    @staticmethod
    def get_by_id(ma_hs): return HocSinh.query.get(ma_hs)
    @staticmethod
    def list(keyword=None, status=None):
        q = HocSinh.query
        if keyword:
            term = '%' + keyword.strip() + '%'
            q = q.filter(or_(HocSinh.ho_ten.ilike(term), HocSinh.email.ilike(term), HocSinh.so_dien_thoai.ilike(term)))
        if status: q = q.filter_by(trang_thai=status)
        return q.order_by(HocSinh.ma_hs.desc()).all()