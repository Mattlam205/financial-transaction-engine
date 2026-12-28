from uuid import uuid4

import pytest
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema


@pytest.fixture
def db_session():
    """Run each database test in a private, rollback-only PostgreSQL schema."""
    from app.database import Base, engine
    from app import models  # noqa: F401 - Register tables only for database tests.

    schema = f"test_{uuid4().hex}"
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(CreateSchema(schema))
            # Only the generated identifier is interpolated. Exclude public.
            connection.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
            Base.metadata.create_all(connection, checkfirst=False)

            # Session.commit() releases a savepoint, leaving the outer transaction open.
            with Session(
                bind=connection,
                autoflush=False,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
        finally:
            transaction.rollback()
