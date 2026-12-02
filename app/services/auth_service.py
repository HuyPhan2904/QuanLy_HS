from app.dao.admin_dao import lay_nguoi_dung_theo_ten


def login(username,password):
    user=lay_nguoi_dung_theo_ten(username.strip())
    return bool(user and user.dang_nhap(password))
