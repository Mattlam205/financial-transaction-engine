from decimal import Decimal

import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import Account, User


@pytest.fixture
def owner(db_session):
    user = User(email="owner@example.test", password_hash="test-hash")
    db_session.add(user)
    db_session.flush()
    return user


def test_create_account_with_default_balance(db_session, owner):
    account = Account(user_id=owner.id)
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    assert isinstance(account.id, int)
    assert account.user_id == owner.id
    assert account.created_at.utcoffset() is not None
    assert isinstance(account.balance, Decimal)
    assert account.balance == Decimal("0.00")


@pytest.mark.parametrize("amount", ["0.00", "0.01", "123.45", "9999999999999999.99"])
def test_balance_round_trip(db_session, owner, amount):
    db_session.add(Account(user_id=owner.id, balance=Decimal(amount)))
    db_session.commit()

    stored = db_session.scalars(select(Account.balance)).one()
    assert isinstance(stored, Decimal)
    assert stored == Decimal(amount)


def test_negative_opening_balance_is_rejected(db_session, owner):
    db_session.add(Account(user_id=owner.id, balance=Decimal("-0.01")))
    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    db_session.rollback()
    assert isinstance(error.value.orig, CheckViolation)
    assert error.value.orig.diag.constraint_name == "ck_accounts_balance_nonnegative"


def test_negative_update_preserves_balance(db_session, owner):
    account = Account(user_id=owner.id, balance=Decimal("100.00"))
    db_session.add(account)
    db_session.commit()

    account.balance = Decimal("-0.01")
    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    db_session.rollback()
    assert isinstance(error.value.orig, CheckViolation)
    assert error.value.orig.diag.constraint_name == "ck_accounts_balance_nonnegative"
    db_session.refresh(account)
    assert account.balance == Decimal("100.00")


def test_account_requires_existing_user(db_session):
    # This test starts with an empty users table.
    db_session.add(Account(user_id=999))
    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    db_session.rollback()
    assert isinstance(error.value.orig, ForeignKeyViolation)


def test_owner_has_multiple_accounts(db_session, owner):
    first = Account(user=owner)
    second = Account(user=owner)
    db_session.add_all([first, second])
    db_session.commit()

    # Reload the relationship from PostgreSQL, independent of insertion order.
    db_session.expire_all()
    assert first.id != second.id
    assert set(owner.accounts) == {first, second}
    assert first.user is owner and second.user is owner
