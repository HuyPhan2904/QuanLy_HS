def create_app(test_config=None):
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static"
    )

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    import app.models

    migrate.init_app(app, db)

    login_manager.login_view = app.config["LOGIN_VIEW"]
    login_manager.login_message = app.config["LOGIN_MESSAGE"]
    login_manager.login_message_category = app.config["LOGIN_MESSAGE_CATEGORY"]

    csrf.init_app(app)

    register_blueprints(app)
    register_error_handlers(app)

    return app