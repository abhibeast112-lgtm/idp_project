"""comment ids are never reused

Revision ID: 39174f31b872
Revises: 47b099002553
"""
from alembic import op
import sqlalchemy as sa

revision = '39174f31b872'
down_revision = '47b099002553'
branch_labels = None
depends_on = None


def rebuild(autoincrement: bool):
    # Only SQLite hands a deleted row's id out again; PostgreSQL sequences never do.
    if op.get_bind().dialect.name != "sqlite":
        return
    with op.batch_alter_table(
            "comments", recreate="always", table_kwargs={"sqlite_autoincrement": autoincrement}):
        pass


def upgrade():
    rebuild(True)


def downgrade():
    rebuild(False)
