"""Dang nhap va dang xuat de xac dinh giao vien/quan tri."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user, login_required
from werkzeug.security import check_password_hash
from app.models import NguoiDung

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('ten_dang_nhap', '').strip()
        password = request.form.get('mat_khau', '')
        user = NguoiDung.query.filter_by(ten_dang_nhap=username).first()
        if user and check_password_hash(user.mat_khau_hash, password):
            login_user(user)
            return redirect(request.args.get('next') or url_for('gradebooks.entry_page'))
        flash('Tên đăng nhập hoặc mật khẩu không đúng.', 'error')
    return render_template('auth/login.html')


@auth_bp.get('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))
