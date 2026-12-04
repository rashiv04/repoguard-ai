from alembic import context
from repoguard.db import engine, Base
from repoguard import models

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
