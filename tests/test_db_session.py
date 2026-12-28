from sqlalchemy import inspect, select, text


def test_session_commit_stays_in_test_schema(db_session):
    from app.models import User

    schema = db_session.scalar(text("SELECT current_schema()"))
    assert schema.startswith("test_")
    assert db_session.scalar(text("SHOW search_path")) == schema
    assert set(inspect(db_session.connection()).get_table_names(schema=schema)) == {
        "users", "accounts"
    }

    email = "fixture@example.test"
    db_session.add(User(email=email, password_hash="test-only"))
    db_session.commit()

    assert db_session.scalar(select(User.email)) == email
    assert db_session.scalar(text("SELECT current_schema()")) == schema
