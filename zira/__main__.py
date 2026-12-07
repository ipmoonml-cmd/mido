import sys
from pathlib import Path

# ── console encoding ─────────────────────────────────────────────────────────
# The bot prints a lot of Arabic text.  On Windows the console defaults to a
# legacy code page (cp1252/…), which makes those prints raise
# UnicodeEncodeError and kills the process.  Reconfigure - and replace
# unprintable characters instead of crashing.
for _name in ("stdout", "stderr"):
    try:
        getattr(sys, _name).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ── setup / diagnostics commands ─────────────────────────────────────────────
# These run *before* the userbot package is imported: importing `zira` starts
# the Telegram clients and requires a working session, which is exactly what
# a fresh machine does not have yet.
CLI_COMMANDS = {"setup", "check", "import-session", "sessions", "repair", "version"}
if len(sys.argv) > 1 and sys.argv[1] in CLI_COMMANDS:
    _ROOT = Path(__file__).resolve().parent.parent
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    from mido.setup_cli import main as _setup_main

    raise SystemExit(_setup_main(sys.argv[1:]))

import asyncio  # noqa: E402
import zira  # noqa: E402
from zira import BOTLOG_CHATID, PM_LOGGER_GROUP_ID  # noqa: E402
from telethon import functions  # noqa: E402
from .Config import Config  # noqa: E402
from .core.logger import logging  # noqa: E402
from .core.loop import close_loop, get_loop  # noqa: E402
from .core.session import SESSION_LOCK, zedub  # noqa: E402
from .utils import autoname, autovars, mybot  # noqa: E402
from .utils import add_bot_to_logger_group, load_plugins, setup_bot, startupmessage, verifyLoggerGroup  # noqa: E402
from .utils.loggroups import ensure_log_groups_startup  # noqa: E402

LOGS = logging.getLogger("Mido")
cmdhr = Config.COMMAND_HAND_LER

try:
    LOGS.info("⌭ جـارِ تحميـل الملحقـات ⌭")
    get_loop().run_until_complete(autovars())
    LOGS.info("✓ تـم تحميـل الملحقـات .. بنجـاح ✓")
except Exception as e:
    LOGS.error(f"- {e}")

try:
    LOGS.info("⌭ بـدء تنزيـل Mido ⌭")
    get_loop().run_until_complete(setup_bot())
    LOGS.info("✓ تـم تنزيـل Mido .. بـنجـاح ✓")
except Exception as e:
    LOGS.error(f"{str(e)}")
    SESSION_LOCK.release()
    sys.exit()

# autoname() must run AFTER setup_bot(): it uses bot.get_me() on the
# connected user client (it no longer connects the client itself).
if not Config.ALIVE_NAME:
    try:
        LOGS.info("⌭ بـدء إضافة الاسـم التلقـائـي ⌭")
        get_loop().run_until_complete(autoname())
        LOGS.info("✓ تـم إضافة فار الاسـم .. بـنجـاح ✓")
    except Exception as e:
        LOGS.error(f"- {e}")

class CatCheck:
    def __init__(self):
        self.sucess = True
Catcheck = CatCheck()

try:
    LOGS.info("⌭ بـدء إنشـاء البـوت التلقـائـي ⌭")
    get_loop().run_until_complete(mybot())
    LOGS.info("✓ تـم إنشـاء البـوت .. بـنجـاح ✓")
except Exception as e:
    LOGS.error(f"- {e}")

# saves() is a disabled no-op (force-subscribe was removed on purpose):
# there is nothing to run, so just record that state in the log.
LOGS.info("⌭ الاشتراك الإجباري معطّل — saves() فارغة ولا يوجد ما يُشغَّل ⌭")


async def startup_process():
    await ensure_log_groups_startup(zedub)
    await verifyLoggerGroup()
    plugins_ok, plugins_failed = await load_plugins("plugins")
    assistant_ok, assistant_failed = await load_plugins("assistant")
    failed_plugins = plugins_failed + assistant_failed
    if plugins_ok + assistant_ok == 0:
        # A bot with zero plugins answers nothing — stop instead of
        # looking alive while every command is dead.
        LOGS.critical("لم يتم تحميل أي ملحق — إيقاف التشغيل بدل العمل بلا أوامر")
        sys.exit(1)
    if failed_plugins:
        LOGS.warning(f"فشل تحميل الملحقات التالية: {', '.join(failed_plugins)}")
        try:
            await zedub.send_message(
                Config.OWNER_ID,
                "⚠️ **فشل تحميل بعض الملحقات:**\n"
                + "\n".join(f"• `{name}`" for name in failed_plugins),
            )
        except Exception as e:
            LOGS.error(f"تعذّر إبلاغ المالك بالملحقات الفاشلة: {e}")
    LOGS.info(f"⌔ تـم تنصيـب Mido . . بنجـاح ✓ \n⌔ لـ إظهـار الاوامـر ارسـل (.الاوامر)")
    await verifyLoggerGroup()
    # Read the log-group ids fresh from the zira package: the module-level
    # imports above are bound once at load time, but ensure_log_groups_startup
    # (called first in this function) may have created the groups and
    # refreshed zira.BOTLOG_CHATID / zira.PM_LOGGER_GROUP_ID in this same run.
    import zira

    await add_bot_to_logger_group(zira.BOTLOG_CHATID)
    if zira.PM_LOGGER_GROUP_ID != -100:
        await add_bot_to_logger_group(zira.PM_LOGGER_GROUP_ID)
    await startupmessage()
    Catcheck.sucess = True
    return


get_loop().run_until_complete(startup_process())


def _shutdown() -> None:
    """Close both clients, release the session lock, stop the loop."""
    for client in (getattr(zedub, "tgbot", None), zedub):
        if client is None:
            continue
        try:
            get_loop().run_until_complete(client.disconnect())
        except Exception:
            pass
    try:
        SESSION_LOCK.release()
    except Exception:
        pass
    try:
        close_loop()
    except Exception:
        pass


try:
    if len(sys.argv) not in (1, 3, 4):
        zedub.disconnect()
    elif not Catcheck.sucess:
        zedub.disconnect()
    else:
        try:
            zedub.run_until_disconnected()
        except ConnectionError:
            pass
finally:
    _shutdown()
