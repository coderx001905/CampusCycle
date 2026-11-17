"""Add driver role and transfer driver assignment.

Revision ID: b8c4d2e1f03a
Revises: 2d1946b08dd1
Create Date: 2026-11-17 06:10:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b8c4d2e1f03a"
down_revision: Union[str, None] = "2d1946b08dd1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CK_USERS_ROLE_UPGRADE = "role IN ('platform_admin', 'college_representative', 'driver')"
CK_USERS_ROLE_COLLEGE_UPGRADE = (
    "(role = 'platform_admin' AND college_id IS NULL) OR "
    "(role IN ('college_representative', 'driver') AND college_id IS NOT NULL)"
)

CK_USERS_ROLE_DOWNGRADE = "role IN ('platform_admin', 'college_representative')"
CK_USERS_ROLE_COLLEGE_DOWNGRADE = (
    "(role = 'platform_admin' AND college_id IS NULL) OR "
    "(role = 'college_representative' AND college_id IS NOT NULL)"
)


def upgrade() -> None:
    bind = op.get_bind()
    foreign_keys_enabled = bind.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1

    with op.get_context().autocommit_block():
        if foreign_keys_enabled:
            bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
        try:
            with op.batch_alter_table("users", recreate="always") as batch_op:
                batch_op.add_column(sa.Column("phone", sa.String(length=30), nullable=True))
                batch_op.drop_constraint("ck_users_role", type_="check")
                batch_op.create_check_constraint("ck_users_role", CK_USERS_ROLE_UPGRADE)
                batch_op.drop_constraint("ck_users_role_college", type_="check")
                batch_op.create_check_constraint("ck_users_role_college", CK_USERS_ROLE_COLLEGE_UPGRADE)

            bind.exec_driver_sql("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower ON users (lower(email))")

            with op.batch_alter_table("transfers", recreate="always") as batch_op:
                batch_op.add_column(
                    sa.Column(
                        "assigned_driver_user_id",
                        sa.Integer(),
                        nullable=True,
                    )
                )
                batch_op.create_foreign_key(
                    "fk_transfers_assigned_driver_user_id_users",
                    "users",
                    ["assigned_driver_user_id"],
                    ["id"],
                    ondelete="RESTRICT",
                )
                batch_op.create_index(
                    "ix_transfers_assigned_driver_user_id_status",
                    ["assigned_driver_user_id", "status"],
                    unique=False,
                )
        finally:
            if foreign_keys_enabled:
                bind.exec_driver_sql("PRAGMA foreign_keys=ON")

        violations = bind.exec_driver_sql("PRAGMA foreign_key_check").all()
        if violations:
            raise RuntimeError(
                f"Foreign-key violations after driver migration: {violations}"
            )


def downgrade() -> None:
    bind = op.get_bind()
    foreign_keys_enabled = bind.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1

    with op.get_context().autocommit_block():
        if foreign_keys_enabled:
            bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
        try:
            with op.batch_alter_table("transfers", recreate="always") as batch_op:
                batch_op.drop_index("ix_transfers_assigned_driver_user_id_status")
                batch_op.drop_constraint("fk_transfers_assigned_driver_user_id_users", type_="foreignkey")
                batch_op.drop_column("assigned_driver_user_id")

            with op.batch_alter_table("users", recreate="always") as batch_op:
                batch_op.drop_constraint("ck_users_role", type_="check")
                batch_op.create_check_constraint("ck_users_role", CK_USERS_ROLE_DOWNGRADE)
                batch_op.drop_constraint("ck_users_role_college", type_="check")
                batch_op.create_check_constraint("ck_users_role_college", CK_USERS_ROLE_COLLEGE_DOWNGRADE)
                batch_op.drop_column("phone")

            bind.exec_driver_sql("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower ON users (lower(email))")
        finally:
            if foreign_keys_enabled:
                bind.exec_driver_sql("PRAGMA foreign_keys=ON")

        violations = bind.exec_driver_sql("PRAGMA foreign_key_check").all()
        if violations:
            raise RuntimeError(
                f"Foreign-key violations after driver downgrade: {violations}"
            )
