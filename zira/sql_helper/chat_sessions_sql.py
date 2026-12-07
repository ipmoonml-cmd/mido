from datetime import datetime

from sqlalchemy import Column, Integer, String, UnicodeText

from . import BASE, SESSION


class ChatSession(BASE):
    __tablename__ = "chat_sessions"
    # telegram user id
    user_id = Column(Integer, primary_key=True)
    first_name = Column(UnicodeText)
    username = Column(String(64))
    # "open" / "closed"
    status = Column(String(16))
    # ISO timestamp of when the session was (last) opened
    started_at = Column(String(32))
    # who this chat is with (the other side): owner id or a subscriber id
    target_id = Column(Integer, nullable=True)
    target_name = Column(UnicodeText, nullable=True)

    def __init__(
        self,
        user_id,
        first_name,
        username,
        status,
        started_at,
        target_id=None,
        target_name=None,
    ):
        self.user_id = user_id
        self.first_name = first_name
        self.username = username
        self.status = status
        self.started_at = started_at
        self.target_id = target_id
        self.target_name = target_name


ChatSession.__table__.create(bind=SESSION.get_bind(), checkfirst=True)


def _now_iso():
    return datetime.now().isoformat(timespec="seconds")


def open_session(user_id, first_name, username, target_id=None, target_name=None):
    """Open a chat session (upsert). Returns True."""
    try:
        row = (
            SESSION.query(ChatSession)
            .filter(ChatSession.user_id == user_id)
            .first()
        )
        if row is None:
            row = ChatSession(
                user_id,
                first_name,
                username,
                "open",
                _now_iso(),
                target_id,
                target_name,
            )
            SESSION.add(row)
        else:
            row.first_name = first_name
            row.username = username
            row.status = "open"
            row.started_at = _now_iso()
            row.target_id = target_id
            row.target_name = target_name
        SESSION.commit()
        return True
    finally:
        SESSION.close()


def close_session(user_id):
    """Close an open chat session. Returns True if one was open."""
    try:
        row = (
            SESSION.query(ChatSession)
            .filter(ChatSession.user_id == user_id)
            .first()
        )
        if row is None or row.status != "open":
            return False
        row.status = "closed"
        SESSION.commit()
        return True
    finally:
        SESSION.close()


def is_session_open(user_id):
    """True only when a row exists with status 'open'."""
    try:
        row = (
            SESSION.query(ChatSession)
            .filter(ChatSession.user_id == user_id)
            .first()
        )
        return row is not None and row.status == "open"
    finally:
        SESSION.close()


def get_open_sessions():
    """List of open ChatSession rows."""
    try:
        return (
            SESSION.query(ChatSession)
            .filter(ChatSession.status == "open")
            .all()
        )
    finally:
        SESSION.close()


def get_session(user_id):
    """The ChatSession row for a user, or None."""
    try:
        return (
            SESSION.query(ChatSession)
            .filter(ChatSession.user_id == user_id)
            .first()
        )
    finally:
        SESSION.close()


def get_session_by_target(target_id):
    """The open session whose target is this user, or None."""
    try:
        return (
            SESSION.query(ChatSession)
            .filter(
                ChatSession.target_id == target_id,
                ChatSession.status == "open",
            )
            .first()
        )
    finally:
        SESSION.close()
