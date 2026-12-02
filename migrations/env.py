"""Alembic env: SQLite batch migration trong mot giao dich, kiem tra FK."""
import logging
from logging.config import fileConfig
from flask import current_app
from alembic import context

config=context.config
if config.config_file_name: fileConfig(config.config_file_name)
logger=logging.getLogger('alembic.env')
target_db=current_app.extensions['migrate'].db


def get_engine(): return target_db.engine

def get_metadata(): return target_db.metadata


config.set_main_option('sqlalchemy.url',get_engine().url.render_as_string(hide_password=False).replace('%','%%'))


def run_migrations_offline():
    # Migration co backfill du lieu thuc; khong the sinh SQL offline day du.
    raise RuntimeError('Cac migration dong bo can ket noi database de kiem tra va backfill du lieu.')


def run_migrations_online():
    def process_revision_directives(ctx,revision,directives):
        if getattr(config.cmd_opts,'autogenerate',False) and directives[0].upgrade_ops.is_empty():
            directives[:]=[]; logger.info('No changes in schema detected.')
    args=dict(current_app.extensions['migrate'].configure_args)
    args.setdefault('process_revision_directives',process_revision_directives)
    with get_engine().connect() as connection:
        if connection.dialect.name!='sqlite':
            context.configure(connection=connection,target_metadata=get_metadata(),**args)
            with context.begin_transaction(): context.run_migrations()
            return
        # Chi tat FK trong ket noi migration; BEGIN truoc DDL de rollback ca schema.
        connection.exec_driver_sql('PRAGMA foreign_keys=OFF')
        connection.commit()
        try:
            connection.exec_driver_sql('BEGIN IMMEDIATE')
            args['transactional_ddl']=True
            context.configure(connection=connection,target_metadata=get_metadata(),**args)
            with context.begin_transaction(): context.run_migrations()
            if connection.exec_driver_sql('PRAGMA foreign_key_check').fetchall():
                raise RuntimeError('Migration co vi pham khoa ngoai; rollback.')
            connection.commit()
        except Exception:
            connection.rollback(); raise
        finally:
            connection.exec_driver_sql('PRAGMA foreign_keys=ON'); connection.commit()


if context.is_offline_mode(): run_migrations_offline()
else: run_migrations_online()
