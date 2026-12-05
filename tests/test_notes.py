import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Note, User
from app.services import note_service


# KEEP YOUR EXISTING TEST_DATABASE_URL HERE
TEST_DATABASE_URL = "mysql+pymysql://notevault:notevault_pass@localhost:3306/notevault_test"

engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def create_user(db, email):
    user = User(
        email=email,
        name="Test User",
        hashed_password="test123"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_note(db, user, title="Test Note"):
    note = Note(
        title=title,
        content="Testing soft delete",
        user_id=user.id
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def test_database_connection(db):
    assert db is not None


# 1. Soft delete removes note from active notes
def test_soft_delete_note(db):
    user = create_user(db, "test@example.com")
    note = create_note(db, user)

    note_service.delete_note(db, user, note.id)

    assert note.deleted_at is not None
    assert note not in note_service.list_notes(db, user)


# 2. Deleted note appears in trash
def test_deleted_note_appears_in_trash(db):
    user = create_user(db, "trash@example.com")
    note = create_note(db, user)

    note_service.delete_note(db, user, note.id)
    trash = note_service.list_deleted_note(db, user)

    assert len(trash) == 1
    assert trash[0].id == note.id


# 3. Restore brings note back to active notes
def test_restore_note(db):
    user = create_user(db, "restore@example.com")
    note = create_note(db, user)

    note_service.delete_note(db, user, note.id)
    restored = note_service.restore_note(db, user, note.id)

    assert restored.deleted_at is None
    assert restored in note_service.list_notes(db, user)


# 4. Restoring an active note returns 409
def test_restore_active_note_returns_409(db):
    user = create_user(db, "active@example.com")
    note = create_note(db, user)

    with pytest.raises(HTTPException) as exc:
        note_service.restore_note(db, user, note.id)

    assert exc.value.status_code == 409


# 5. Permanently deleting an active note returns 409
def test_permanent_delete_active_note_returns_409(db):
    user = create_user(db, "permanent@example.com")
    note = create_note(db, user)

    with pytest.raises(HTTPException) as exc:
        note_service.permanently_delete_note(db, user, note.id)

    assert exc.value.status_code == 409


# 6. Permanently deleting a trashed note removes it
def test_permanent_delete_trashed_note(db):
    user = create_user(db, "delete@example.com")
    note = create_note(db, user)

    note_service.delete_note(db, user, note.id)
    note_service.permanently_delete_note(db, user, note.id)

    assert db.get(Note, note.id) is None


# 7. Another user cannot access or restore someone else's note
def test_user_isolation(db):
    user_a = create_user(db, "usera@example.com")
    user_b = create_user(db, "userb@example.com")
    note = create_note(db, user_a)

    note_service.delete_note(db, user_a, note.id)

    assert note_service.list_deleted_note(db, user_b) == []

    with pytest.raises(HTTPException) as exc:
        note_service.restore_note(db, user_b, note.id)

    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        note_service.permanently_delete_note(db, user_b, note.id)

    assert exc.value.status_code == 404


# 8. Deleting an already deleted note returns 404
def test_delete_already_deleted_note_returns_404(db):
    user = create_user(db, "alreadydeleted@example.com")
    note = create_note(db, user)

    note_service.delete_note(db, user, note.id)

    with pytest.raises(HTTPException) as exc:
        note_service.delete_note(db, user, note.id)

    assert exc.value.status_code == 404


# 9. Empty trash removes only the user's deleted notes
def test_empty_trash(db):
    user = create_user(db, "empty@example.com")
    active_note = create_note(db, user, "Active Note")
    deleted_note = create_note(db, user, "Deleted Note")

    note_service.delete_note(db, user, deleted_note.id)
    note_service.empty_trash(db, user)

    assert db.get(Note, deleted_note.id) is None
    assert db.get(Note, active_note.id) is not None