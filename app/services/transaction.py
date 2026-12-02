from contextlib import contextmanager
from app.extensions import db


@contextmanager
def write_transaction():
    """SQLite: khoa ghi truoc khi doc lai dieu kien, commit mot lan."""
    try:
        connection = db.session.connection()
        if connection.dialect.name != 'sqlite':
            raise RuntimeError('Project hien chi ho tro SQLite.')
        if connection.connection.driver_connection.in_transaction:
            raise RuntimeError('Giao dich ghi long nhau khong duoc ho tro.')
        connection.exec_driver_sql('BEGIN IMMEDIATE')
        db.session.expire_all()
        yield
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
