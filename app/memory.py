from sqlalchemy.orm import Session

from app.models import Conversation

MAX_TURNS = 10  # 10 user+assistant pairs = 20 messages of context per session


def get_history(db: Session, session_id: str) -> list[dict]:
    rows = (
        db.query(Conversation)
        .filter(Conversation.session_id == session_id)
        .order_by(Conversation.id.desc())
        .limit(MAX_TURNS * 2)
        .all()
    )
    rows.reverse()
    return [{"role": row.role, "content": row.content} for row in rows]


def append_turn(db: Session, session_id: str, user_msg: str, assistant_msg: str) -> None:
    db.add(Conversation(session_id=session_id, role="user", content=user_msg))
    db.add(Conversation(session_id=session_id, role="assistant", content=assistant_msg))
    db.commit()
