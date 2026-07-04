import uuid

from app.db import SessionLocal
from app.memory import append_turn, get_history


def test_empty_history_for_new_session():
    db = SessionLocal()
    result = get_history(db, f"session-{uuid.uuid4()}")
    db.close()
    assert result == []


def test_append_turn_adds_user_and_assistant_messages():
    db = SessionLocal()
    session_id = f"session-{uuid.uuid4()}"
    append_turn(db, session_id, "hello", "hi there")
    history = get_history(db, session_id)
    db.close()
    assert history == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi there"},
    ]


def test_history_capped_at_max_turns():
    db = SessionLocal()
    session_id = f"session-{uuid.uuid4()}"
    for i in range(15):
        append_turn(db, session_id, f"q{i}", f"a{i}")
    history = get_history(db, session_id)
    db.close()
    # capped at 10 turns = 20 messages
    assert len(history) == 20
    # oldest remaining turn should be q5/a5 (turns 0-4 evicted from context window)
    assert history[0] == {"role": "user", "content": "q5"}
