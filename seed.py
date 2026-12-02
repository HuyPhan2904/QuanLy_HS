"""Khoi tao toi thieu sau db upgrade; khong tao ho so HS gia."""
from getpass import getpass
from app import create_app
from app.extensions import db
from app.models import NguoiDung,VaiTro,KhoiLop

app=create_app()

if __name__=='__main__':
    with app.app_context():
        try:
            roles={r.ten_vai_tro:r for r in VaiTro.query.all()}
            for name in ('ADMIN','GIAO_VIEN','GIAO_VU'):
                if name not in roles: roles[name]=VaiTro(ten_vai_tro=name); db.session.add(roles[name])
            for name in ('10','11','12'):
                if not KhoiLop.query.filter_by(ten_khoi=name).first(): db.session.add(KhoiLop(ten_khoi=name))
            if not NguoiDung.query.filter(NguoiDung.vai_tros.any(VaiTro.ten_vai_tro=='ADMIN')).first():
                username=input('Tên đăng nhập ADMIN: ').strip(); password=getpass('Mật khẩu ADMIN mới: '); confirm=getpass('Nhập lại mật khẩu: ')
                if not username or len(username)>50 or len(password)<8 or password!=confirm: raise ValueError('Thông tin tài khoản không hợp lệ.')
                if NguoiDung.query.filter_by(ten_dang_nhap=username).first(): raise ValueError('Tên tài khoản đã tồn tại.')
                admin=NguoiDung(ten_dang_nhap=username,ho_ten='Quản trị viên',vai_tros=[roles['ADMIN']]); admin.set_password(password); db.session.add(admin)
            db.session.commit(); print('Đã kiểm tra dữ liệu khởi tạo. Thiết lập năm học tại /admin/years.')
        except Exception:
            db.session.rollback(); raise
