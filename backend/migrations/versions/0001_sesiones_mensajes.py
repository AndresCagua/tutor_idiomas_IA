"""Crea las tablas de sesiones y mensajes."""

import sqlalchemy as sa
from alembic import context, op

revision = "0001_sesiones_mensajes"
down_revision = None
branch_labels = None
depends_on = None

_SESSION_COLUMNS = {"id", "goal", "level", "owner_id", "created_at"}
_MESSAGE_COLUMNS = {"id", "session_id", "role", "content", "created_at"}


def _validate_existing_table(
    inspector: sa.engine.reflection.Inspector,
    name: str,
    expected: set[str],
) -> None:
    actual = {column["name"] for column in inspector.get_columns(name)}
    if not expected.issubset(actual):
        missing = ", ".join(sorted(expected - actual))
        raise RuntimeError(f"La tabla {name} no es compatible; faltan columnas: {missing}.")


def upgrade() -> None:
    inspector = None if context.is_offline_mode() else sa.inspect(op.get_bind())
    with op.get_context().begin_transaction():
        if inspector is None or not inspector.has_table("practice_sessions"):
            op.create_table(
                "practice_sessions",
                sa.Column("id", sa.Uuid(), nullable=False),
                sa.Column("goal", sa.String(length=50), nullable=False),
                sa.Column("level", sa.String(length=50), nullable=False),
                sa.Column("owner_id", sa.String(length=100), nullable=False),
                sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
                sa.PrimaryKeyConstraint("id"),
            )
        else:
            _validate_existing_table(inspector, "practice_sessions", _SESSION_COLUMNS)

        if inspector is None or not inspector.has_table("practice_messages"):
            op.create_table(
                "practice_messages",
                sa.Column("id", sa.Uuid(), nullable=False),
                sa.Column("session_id", sa.Uuid(), nullable=False),
                sa.Column("role", sa.String(length=20), nullable=False),
                sa.Column("content", sa.Text(), nullable=False),
                sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
                sa.ForeignKeyConstraint(["session_id"], ["practice_sessions.id"]),
                sa.PrimaryKeyConstraint("id"),
            )
        else:
            _validate_existing_table(inspector, "practice_messages", _MESSAGE_COLUMNS)


def downgrade() -> None:
    inspector = None if context.is_offline_mode() else sa.inspect(op.get_bind())
    with op.get_context().begin_transaction():
        if inspector is None or inspector.has_table("practice_messages"):
            op.drop_table("practice_messages")
        if inspector is None or inspector.has_table("practice_sessions"):
            op.drop_table("practice_sessions")
