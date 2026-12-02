"""Add semester/class dates and last lock actor for UC08/UC17.

Revision ID: b3a9d1c7e205
Revises: 611014e58063
"""
from alembic import op
import sqlalchemy as sa

revision = 'b3a9d1c7e205'
down_revision = '611014e58063'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('hoc_ky') as batch:
        batch.add_column(sa.Column('ngay_bat_dau', sa.Date(), nullable=True))
        batch.add_column(sa.Column('ngay_ket_thuc', sa.Date(), nullable=True))

    with op.batch_alter_table('phan_lop') as batch:
        batch.add_column(sa.Column('tu_ngay', sa.Date(), nullable=True))
        batch.add_column(sa.Column('den_ngay', sa.Date(), nullable=True))

    with op.batch_alter_table('bang_diem') as batch:
        batch.add_column(sa.Column('ma_nd_cap_nhat_trang_thai', sa.Integer(), nullable=True))
        batch.create_foreign_key(
            'fk_bang_diem_nguoi_cap_nhat_trang_thai',
            'nguoi_dung', ['ma_nd_cap_nhat_trang_thai'], ['ma_nd']
        )


def downgrade():
    with op.batch_alter_table('bang_diem') as batch:
        batch.drop_constraint('fk_bang_diem_nguoi_cap_nhat_trang_thai', type_='foreignkey')
        batch.drop_column('ma_nd_cap_nhat_trang_thai')

    with op.batch_alter_table('phan_lop') as batch:
        batch.drop_column('den_ngay')
        batch.drop_column('tu_ngay')

    with op.batch_alter_table('hoc_ky') as batch:
        batch.drop_column('ngay_ket_thuc')
        batch.drop_column('ngay_bat_dau')
