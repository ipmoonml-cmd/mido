import sys
from pathlib import Path

# The `mido` helper package lives next to the `zira` package (repository
# root).  Make sure it is importable no matter where the interpreter was
# started from.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from telethon.errors import AccessTokenExpiredError, AccessTokenInvalidError
from telethon.network.connection.tcpabridged import ConnectionTcpAbridged

from mido.session import (
    SessionLockedError,
    acquire_session_lock,
    locate_session,
    resolve_session_dir,
    session_source,
)

from ..Config import Config
from .bothseesion import bothseesion
from .client import ZedUserBotClient
from .logger import logging

LOGS = logging.getLogger("Mido")
__version__ = "2.10.6"


def _get_proxy():
    import os, urllib.parse
    u = urllib.parse.urlparse(os.getenv("https_proxy") or os.getenv("HTTPS_PROXY") or "")
    if not u.hostname or not u.port:
        return None
    return ("http", u.hostname, u.port, u.username, u.password)

_proxy = _get_proxy()

# ── session resolution ───────────────────────────────────────────────────────
# `data/sessions/<SESSION_NAME>.session` is the managed location.  When an
# older deployment still has the file next to the code (the legacy layout) it
# is picked up automatically, so upgrades never log the account out.
_session_dir = resolve_session_dir(getattr(Config, "SESSION_DIR", None))
user_session = locate_session(
    getattr(Config, "SESSION_NAME", None) or "Mido", directory=_session_dir
)
bot_session = locate_session(
    getattr(Config, "BOT_SESSION_NAME", None) or "ZedTgbot", directory=_session_dir
)
_source = session_source(
    getattr(Config, "STRING_SESSION", None),
    prefer=getattr(Config, "SESSION_SOURCE", None),
    file_exists=user_session.exists,
)

# SESSION_SOURCE=string means: session only, never phone/code login.
# If no STRING_SESSION is configured, fail fast instead of silently
# falling back to a file session (which would prompt for a phone number).
# SESSION_SOURCE itself is optional: with the default ("auto") the bot
# already uses STRING_SESSION when no session file exists, so on a host
# only STRING_SESSION + TG_BOT_TOKEN have to be set.
if (getattr(Config, "SESSION_SOURCE", None) or "auto").strip().lower() == "string" and not getattr(
    Config, "STRING_SESSION", None
):
    print(
        "✘ SESSION_SOURCE=string لكن STRING_SESSION مش موجود في .env — "
        "البوت مش هيطلب رقم هاتف ولا كود. حط سيشن الحساب في STRING_SESSION الأول."
    )
    sys.exit(1)

# No session anywhere (no file, no STRING_SESSION) and no terminal to ask
# for a phone number (e.g. on Railway/Docker): fail fast with a clear
# message instead of prompting for a phone number that can never arrive
# (Telethon would crash with EOFError).
try:
    _stdin_is_tty = bool(sys.stdin and sys.stdin.isatty())
except Exception:
    _stdin_is_tty = False
if (
    _source == "file"
    and not user_session.exists
    and not getattr(Config, "STRING_SESSION", None)
    and not _stdin_is_tty
):
    print(
        "✘ مفيش سيشن خالص (لا ملف ولا STRING_SESSION) ومفيش ترمينال يطلب رقم هاتف — "
        "حط سيشن الحساب في STRING_SESSION الأول."
    )
    sys.exit(1)

if _source == "string":
    session = bothseesion(Config.STRING_SESSION, LOGS)
    LOGS.info("⌔ جلسة المستخدم: STRING_SESSION (نصية)")
else:
    _session_dir.mkdir(parents=True, exist_ok=True)
    session = str(user_session.stem)
    LOGS.info(f"⌔ جلسة المستخدم: ملف {user_session.file}")
    if user_session.legacy:
        LOGS.info(
            "⌔ (نسخة قديمة) الجلسة الموجودة بجوار الكود هي المستخدمة — "
            f"لنقلها لاحقًا إلى {_session_dir} استخدم: python mido_setup.py import-session"
        )

# ── one process per session ─────────────────────────────────────────────────
# Telethon's SQLite sessions are not safe to write from two processes.  A lock
# file next to the session prevents that (stale locks from killed processes
# are replaced automatically).
try:
    SESSION_LOCK = acquire_session_lock(user_session)
except SessionLockedError as _lock_exc:
    print(f"✘ {_lock_exc}")
    sys.exit(1)

try:
    zedub = ZedUserBotClient(
        session=session,
        api_id=Config.APP_ID,
        api_hash=Config.API_HASH,
        app_version=__version__,
        connection=ConnectionTcpAbridged,
        auto_reconnect=True,
        connection_retries=None,
        proxy=_proxy,
    )
except Exception as e:
    print(
        f"STRING_SESSION CODE WRONG MAKE A NEW SESSION - {e}\n كود سيشن تيليثـون غير صالح .. قم باستخـراج كود جديد ؟!"
    )
    SESSION_LOCK.release()
    sys.exit()


try:
    zedub.tgbot = tgbot = ZedUserBotClient(
        session=str(bot_session.stem),
        api_id=Config.APP_ID,
        api_hash=Config.API_HASH,
        app_version=__version__,
        connection=ConnectionTcpAbridged,
        auto_reconnect=True,
        connection_retries=None,
        proxy=_proxy,
    ).start(bot_token=Config.TG_BOT_TOKEN)
except AccessTokenExpiredError as e:
    LOGS.error("توكن البوت غير صالح قم باستبداله بتوكن جديد من بوت فاذر: %s", e)
    zedub.tgbot = None
    sys.exit(1)
except AccessTokenInvalidError as e:
    LOGS.error("توكن البوت غير صحيح قم باستبداله بتوكن جديد من بوت فاذر: %s", e)
    zedub.tgbot = None
    sys.exit(1)
