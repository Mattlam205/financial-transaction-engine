import pytest
from psycopg.errors import NotNullViolation, UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import User


def test_create_user_with_generated_id_and_timestamp(db_session):
    user = User(email="alice@example.test", password_hash="test-hash")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.email == "alice@example.test"
    assert user.password_hash == "test-hash"
    assert isinstance(user.id, int)
    assert user.created_at.utcoffset() is not None


def test_duplicate_email_preserves_original_user(db_session):
    email = "alice@example.test"
    db_session.add(User(email=email, password_hash="original-hash"))
    db_session.commit()

    db_session.add(User(email=email, password_hash="duplicate-hash"))
    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    db_session.rollback()
    assert isinstance(error.value.orig, UniqueViolation)
    assert db_session.scalars(select(User.password_hash)).one() == "original-hash"


@pytest.mark.parametrize("column", ["email", "password_hash"])
def test_user_required_columns_reject_null(db_session, column):
    values = {"email": "alice@example.test", "password_hash": "test-hash"}
    values[column] = None
    db_session.add(User(**values))

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    db_session.rollback()
    assert isinstance(error.value.orig, NotNullViolation)
    assert error.value.orig.diag.column_name == column
