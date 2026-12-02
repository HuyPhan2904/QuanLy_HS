from urllib.parse import urlsplit
from flask import Blueprint, flash, redirect, render_template, request, url_for, session
from flask_login import login_required, current_user
from app.services import auth_service

auth_bp=Blueprint('auth',__name__)

@auth_bp.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        username=request.form.get('ten_dang_nhap','')
        if auth_service.login(username,request.form.get('mat_khau','')):
            target=request.args.get('next','')
            try: parsed=urlsplit(target)
            except ValueError: parsed=urlsplit(''); target='' 
            if target.startswith('/') and not target.startswith('//') and not parsed.netloc and not parsed.scheme and '\\' not in target and not any(ord(c)<32 for c in target): return redirect(target)
            return redirect(url_for('main.home'))
        flash('Tên đăng nhập, mật khẩu hoặc trạng thái tài khoản không hợp lệ.','error')
    return render_template('auth/login.html')

@auth_bp.post('/logout')
@login_required
def logout():
    current_user.dang_xuat()
    session.clear()
    return redirect(url_for('auth.login'))
