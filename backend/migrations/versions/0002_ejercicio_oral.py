"""Agrega el estado textual del ejercicio oral guiado."""

import sqlalchemy as sa
from alembic import op
from alembic.context import is_offline_mode

revision = "0002_ejercicio_oral"
down_revision = "0001_sesiones_mensajes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if is_offline_mode():
        op.add_column("practice_sessions", sa.Column("oral_exercise", sa.JSON(), nullable=True))
        return
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("practice_sessions")}
    if "oral_exercise" not in columns:
        op.add_column("practice_sessions", sa.Column("oral_exercise", sa.JSON(), nullable=True))


def downgrade() -> None:
    if is_offline_mode():
        op.drop_column("practice_sessions", "oral_exercise")
        return
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("practice_sessions")}
    if "oral_exercise" in columns:
        op.drop_column("practice_sessions", "oral_exercise")
