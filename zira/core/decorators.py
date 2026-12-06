import asyncio

from telethon.errors import FloodWaitError, MessageNotModifiedError
from telethon.events import CallbackQuery

from ..Config import Config
from ..sql_helper.globals import gvarstatus


def _session_owner():
    """(id, username) of the account the userbot is logged into, or (0, '').

    The session *is* the identity: whoever's account the bot runs on is the
    owner, recognised automatically — no hardcoded id/username needed.
    """
    try:
        from .session import zedub

        uid = zedub.uid or 0
        username = ""
        try:
            me = getattr(zedub, "me", None)
            username = (me and getattr(me, "username", None)) or ""
        except Exception:
            username = ""
        return uid, username
    except Exception:
        return 0, ""


def check_owner(func):
    async def wrapper(c_q: CallbackQuery):
        session_uid, session_username = _session_owner()
        clicker_id = c_q.query.user_id or 0
        clicker_username = ""
        try:
            sender = c_q.sender
            clicker_username = (sender and getattr(sender, "username", None)) or ""
        except Exception:
            clicker_username = ""
        if clicker_id and (
            clicker_id == Config.OWNER_ID
            or clicker_id in Config.SUDO_USERS
            or clicker_id == session_uid
            or (
                session_username
                and clicker_username
                and clicker_username.lower() == session_username.lower()
            )
        ):
            try:
                await func(c_q)
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 5)
            except MessageNotModifiedError:
                pass
        else:
            HELP_TEXT = (
                gvarstatus("HELP_TEXT")
                or "- عـذراً .. هـذه اللوحـه خاصـه بـ مـالك البـوت\n\n- قم بتنصيب بوت خاص بك من القناة @Mido"
            )
            await c_q.answer(
                HELP_TEXT,
                alert=True,
            )

    return wrapper
