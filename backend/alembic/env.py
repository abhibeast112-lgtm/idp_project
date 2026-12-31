from alembic import context

from app import models  # noqa: F401  (registers the tables)
from app.config import get_settings
from app.db import Base, make_engine

engine = make_engine(get_settings().sqlalchemy_url)
with engine.connect() as connection:
    if connection.dialect.name == "sqlite":
        # SQLite alters a table by rebuilding it, which foreign keys would block.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
