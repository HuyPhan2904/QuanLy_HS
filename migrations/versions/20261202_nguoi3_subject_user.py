"""Cap nhat MonHoc, KhoiMonHoc, NguoiDung va VaiTro theo UML.

Revision ID: 20261202_nguoi3
Revises: 20261202_merge_heads
"""

import json
import os
from unicodedata import normalize

from alembic import op
import sqlalchemy as sa

revision = "20261202_nguoi3"
down_revision = "20261202_merge_heads"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    if conn.dialect.name != "sqlite":
        raise RuntimeError("Migration nay duoc viet cho SQLite cua project.")
    if conn.exec_driver_sql("PRAGMA foreign_keys").scalar():
        raise RuntimeError("SQLite foreign_keys dang bat; can migration co kiem soat tren ban sao DB.")

    if conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("Database cu co khoa ngoai khong hop le; can sua truoc migration.")

    # Kiem tra toan bo du lieu cu truoc khi thay doi schema.
    names = conn.execute(sa.text("SELECT ma_mon, ten_mon FROM mon_hoc")).mappings().all()
    normalized = []
    keys = set()
    for row in names:
        name = normalize("NFC", " ".join(row["ten_mon"].split()))
        key = normalize("NFC", name.casefold())
        if not name or len(name) > 100 or key in keys:
            raise RuntimeError("Ten mon rong/trung sau chuan hoa; can sua du lieu cu truoc.")
        keys.add(key)
        normalized.append({"id": row["ma_mon"], "name": name, "key": key})

    years = set(conn.execute(sa.text("SELECT ma_nam_hoc FROM nam_hoc")).scalars())
    links = [(r[0], r[1]) for r in conn.execute(sa.text("SELECT ma_khoi, ma_mon FROM khoi_mon_hoc"))]
    mapping = json.loads(os.getenv("KHOI_MON_HOC_YEAR_MAP", "{}"))
    if not isinstance(mapping, dict):
        raise RuntimeError("KHOI_MON_HOC_YEAR_MAP phai la JSON object.")
    migrated = set()
    for grade, subject in links:
        ids = mapping.get(f"{grade}:{subject}")
        if ids is None and len(years) == 1:
            ids = list(years)
        if not isinstance(ids, list) or not ids or any(type(y) is not int or y not in years for y in ids):
            raise RuntimeError(f"Can xac nhan nam hoc cua lien ket khoi {grade}, mon {subject} trong KHOI_MON_HOC_YEAR_MAP.")
        migrated.update((grade, subject, y) for y in ids)
    # Phan cong cu van tham chieu ma_mon va lop; khong duoc mat lien ket cua phan cong.
    for grade, subject, year in conn.execute(sa.text(
        "SELECT l.ma_khoi, p.ma_mon, l.ma_nam_hoc FROM phan_cong_giang_day p JOIN lop l ON l.ma_lop=p.ma_lop"
    )):
        if (grade, subject, year) not in migrated:
            raise RuntimeError(f"Phan cong hien co chua duoc anh xa mon-khoi-nam: {grade}:{subject}:{year}.")
    users = conn.execute(sa.text("SELECT ma_nd, vai_tro FROM nguoi_dung")).mappings().all()
    roles = ("ADMIN", "GIAO_VIEN", "GIAO_VU")
    if any(u["vai_tro"] not in roles for u in users):
        raise RuntimeError("Vai tro cu khong hop le; can doi chieu du lieu.")

    # MonHoc: bo sung khoa ten va phien ban; giu nguyen ma_mon.
    op.add_column("mon_hoc", sa.Column("ten_mon_chuan", sa.String(300), nullable=True))
    op.add_column("mon_hoc", sa.Column("phien_ban", sa.Integer(), server_default="1", nullable=False))
    for row in normalized:
        conn.execute(sa.text("UPDATE mon_hoc SET ten_mon=:name, ten_mon_chuan=:key WHERE ma_mon=:id"), row)
    # Tao unique index thay cho rebuild mon_hoc (dang duoc bang khac tham chieu).
    op.create_index("uq_mon_hoc_ten_mon_chuan", "mon_hoc", ["ten_mon_chuan"], unique=True)
    # SQLite can rebuild de ap dat NOT NULL; khong thay doi ma mon.
    with op.batch_alter_table("mon_hoc", recreate="always") as batch:
        batch.alter_column("ten_mon_chuan", existing_type=sa.String(300), nullable=False)
        batch.alter_column("phien_ban", existing_type=sa.Integer(), server_default=None)

    # KhoiMonHoc: chuyen khoa ghep cu sang ma_ap_dung, them nam hoc va trang thai.
    op.create_table(
        "khoi_mon_hoc_v2",
        sa.Column("ma_ap_dung", sa.Integer(), primary_key=True),
        sa.Column("ma_khoi", sa.Integer(), sa.ForeignKey("khoi_lop.ma_khoi"), nullable=False),
        sa.Column("ma_mon", sa.Integer(), sa.ForeignKey("mon_hoc.ma_mon"), nullable=False),
        sa.Column("ma_nam_hoc", sa.Integer(), sa.ForeignKey("nam_hoc.ma_nam_hoc"), nullable=False),
        sa.Column("trang_thai", sa.String(20), nullable=False),
        sa.Column("phien_ban", sa.Integer(), nullable=False),
        sa.UniqueConstraint("ma_mon", "ma_khoi", "ma_nam_hoc", name="uq_mon_khoi_nam_hoc"),
        sa.CheckConstraint("trang_thai IN ('DANG_AP_DUNG', 'NGUNG_AP_DUNG')", name="ck_khoi_mon_hoc_trang_thai"),
    )
    for grade, subject, year in sorted(migrated):
        conn.execute(sa.text("INSERT INTO khoi_mon_hoc_v2 (ma_khoi, ma_mon, ma_nam_hoc, trang_thai, phien_ban) VALUES (:g,:s,:y,'DANG_AP_DUNG',1)"), {"g": grade, "s": subject, "y": year})
    op.drop_table("khoi_mon_hoc")
    op.rename_table("khoi_mon_hoc_v2", "khoi_mon_hoc")

    # NguoiDung: giu ma_nd va mat_khau_hash cu; them trang thai tai khoan.
    with op.batch_alter_table("nguoi_dung", recreate="always") as batch:
        batch.drop_constraint("ck_nguoi_dung_vai_tro", type_="check")
        batch.drop_column("vai_tro")
        batch.add_column(sa.Column("trang_thai", sa.String(20), nullable=False, server_default="HOAT_DONG"))
        batch.create_check_constraint("ck_nguoi_dung_trang_thai", "trang_thai IN ('HOAT_DONG', 'TAM_KHOA', 'DA_KHOA')")
    op.create_table(
        "vai_tro",
        sa.Column("ma_vai_tro", sa.Integer(), primary_key=True),
        sa.Column("ten_vai_tro", sa.String(20), nullable=False, unique=True),
    )
    op.create_table(
        "nguoi_dung_vai_tro",
        sa.Column("ma_nd", sa.Integer(), sa.ForeignKey("nguoi_dung.ma_nd"), primary_key=True),
        sa.Column("ma_vai_tro", sa.Integer(), sa.ForeignKey("vai_tro.ma_vai_tro"), primary_key=True),
    )
    role_ids = {role: index for index, role in enumerate(roles, 1)}
    for role, index in role_ids.items():
        conn.execute(sa.text("INSERT INTO vai_tro (ma_vai_tro, ten_vai_tro) VALUES (:id, :role)"), {"id": index, "role": role})
    for user in users:
        conn.execute(sa.text("INSERT INTO nguoi_dung_vai_tro (ma_nd, ma_vai_tro) VALUES (:uid, :rid)"), {"uid": user["ma_nd"], "rid": role_ids[user["vai_tro"]]})

    # Phat hien vi pham FK thay vi im lang bo qua.
    if conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("Phat hien khoa ngoai khong hop le; khoi phuc ban sao va kiem tra DB.")


def downgrade():
    raise RuntimeError("Downgrade mat nam hoc, trang thai va nhieu vai tro; hay khoi phuc ban sao DB.")
