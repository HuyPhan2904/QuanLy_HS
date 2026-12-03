from pathlib import Path
from flask import Flask
from sqlalchemy import event
from app.config import Config
from app.extensions import csrf, db, login_manager, migrate


def create_app(test_config=None):
    app=Flask(__name__,instance_relative_config=True,template_folder='templates',static_folder='static')
    Path(app.instance_path).mkdir(parents=True,exist_ok=True)
    app.config.from_object(Config)
    if test_config: app.config.update(test_config)
    if not app.config.get("TESTING"):
        key=app.config.get("SECRET_KEY")
        if not isinstance(key,str) or len(key)<32 or key in ("dev-only-change-this-secret-key", "replace-this-with-a-long-random-secret"):
            raise RuntimeError("Hay thiet lap FLASK_SECRET_KEY ngau nhien toi thieu 32 ky tu trong .env hoac moi truong.")
    db.init_app(app)
    from app import models
    from app.models.enums import ENUM_LABELS, enum_label
    from datetime import date, datetime

    @app.template_filter('date_vi')
    def date_vi(value):
        if isinstance(value, date):
            return value.strftime('%d/%m/%Y')
        if isinstance(value, str) and value:
            try:
                return datetime.strptime(value, '%Y-%m-%d').strftime('%d/%m/%Y')
            except ValueError:
                return value
        return ''

    app.add_template_filter(enum_label, 'enum_label')
    app.jinja_env.globals['enum_labels'] = ENUM_LABELS
    with app.app_context():
        if db.engine.dialect.name=='sqlite':
            @event.listens_for(db.engine,'connect')
            def enforce_foreign_keys(connection,record):
                connection.execute('PRAGMA foreign_keys=ON')
    migrate.init_app(app,db)
    login_manager.login_view=app.config['LOGIN_VIEW']
    login_manager.login_message=app.config['LOGIN_MESSAGE']
    login_manager.login_message_category=app.config['LOGIN_MESSAGE_CATEGORY']
    login_manager.init_app(app)
    @login_manager.user_loader
    def load_user(user_id):
        try: user=db.session.get(models.NguoiDung,int(user_id))
        except (TypeError,ValueError,OverflowError): return None
        return user if user and user.is_active else None
    csrf.init_app(app)
    from app.controllers import register_blueprints
    register_blueprints(app)
    register_error_handlers(app)
    return app


def register_error_handlers(app):
    @app.errorhandler(404)
    def page_not_found(error): return {'error':'not_found','message':'Không tìm thấy tài nguyên.'},404
    @app.errorhandler(403)
    def forbidden(error): return {'error':'forbidden','message':'Bạn không có quyền thực hiện thao tác này.'},403
    @app.errorhandler(500)
    def internal_server_error(error): return {'error':'internal_server_error','message':'Đã xảy ra lỗi nội bộ.'},500

    from sqlalchemy.exc import SQLAlchemyError
    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        app.logger.error('Database error: %s', type(error).__name__)
        return {'error':'database_error','message':'Không thể đọc hoặc lưu dữ liệu. Kiểm tra kết quả trước khi thử lại.'},503
