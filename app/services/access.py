"""Xac thuc/phân quyen duy nhat, dung Flask-Login o server."""
from functools import wraps
from flask import abort, current_app
from flask_login import current_user


def require_roles(*roles):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if current_user.is_anonymous:
                return current_app.login_manager.unauthorized()
            if not current_user.is_active or not current_user.is_authenticated or not any(current_user.has_role(r) for r in roles):
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorate
