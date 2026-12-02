"""Tap trung dang ky cac Blueprint cua he thong."""

from app.controllers.academics_controller import academics_bp
from app.controllers.allocation_controller import allocation_bp
from app.controllers.assignments_controller import assignments_bp
from app.controllers.auth_controller import auth_bp
from app.controllers.classes_controller import classes_bp
from app.controllers.exports_controller import exports_bp
from app.controllers.gradebooks_controller import gradebooks_bp
from app.controllers.main_controller import main_bp
from app.controllers.placements_controller import placements_bp
from app.controllers.reports_controller import reports_bp
from app.controllers.students_controller import students_bp
from app.controllers.subjects_controller import subjects_bp
from app.controllers.users_controller import users_bp
from app.controllers.admin_controller import admin_bp


def register_blueprints(app):
    """Dang ky cac nhom URL vao application instance."""
    blueprints = (
        main_bp,
        auth_bp,
        students_bp,
        classes_bp,
        academics_bp,
        allocation_bp,
        placements_bp,
        subjects_bp,
        assignments_bp,
        gradebooks_bp,
        reports_bp,
        exports_bp,
        users_bp,
        admin_bp,
    )

    for blueprint in blueprints:
        app.register_blueprint(blueprint)
