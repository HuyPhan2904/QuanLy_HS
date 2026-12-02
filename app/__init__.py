"""Application package va Flask Application Factory."""

from pathlib import Path

from flask import Flask

from app.config import Config
from app.controllers import register_blueprints
from app.extensions import csrf, db, login_manager, migrate


def create_app(test_config=None):
    """Tao va cau hinh mot Flask application instance.

    Args:
        test_config: Dictionary cau hinh ghi de, thuong dung trong unit test.

    Returns:
        Flask: Ung dung Flask da duoc khoi tao extensions va blueprints.
    """
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static",
    )

    # Tao instance folder neu chua ton tai. SQLite se duoc luu tai day.
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    # Gan extensions vao app, khong tao database/model tai buoc khoi tao nay.
    db.init_app(app)

    # Nạp toàn bộ models để Flask-Migrate nhận diện
    from app import models

    migrate.init_app(app, db)
    login_manager.login_view = app.config["LOGIN_VIEW"]
    login_manager.login_message = app.config["LOGIN_MESSAGE"]
    login_manager.login_message_category = app.config["LOGIN_MESSAGE_CATEGORY"]
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import NguoiDung
        return db.session.get(NguoiDung, int(user_id))
    csrf.init_app(app)

    register_blueprints(app)
    register_error_handlers(app)

    return app


def register_error_handlers(app):
    """Dang ky cac response loi dung chung cho toan ung dung."""

    @app.errorhandler(404)
    def page_not_found(_error):
        return {"error": "not_found", "message": "Không tìm thấy tài nguyên."}, 404

    @app.errorhandler(403)
    def forbidden(_error):
        return {"error": "forbidden", "message": "Bạn không có quyền thực hiện thao tác này."}, 403

    @app.errorhandler(500)
    def internal_server_error(_error):
        return {"error": "internal_server_error", "message": "Đã xảy ra lỗi nội bộ."}, 500
