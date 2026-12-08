# Mido ®
# Ported from ZED (بوت.py) — .بوت command + assistant-side inline branch.
# Mido's Zedthoon.py inline handler only answers ytdl/pmpermit queries, so a
# separate InlineQuery handler for "بوت" here does not double-answer.
# ZED links replaced with Mido's repo and channel.

from platform import python_version

from telethon import Button, version
from telethon.events import InlineQuery

from . import zedub, zedversion

from ..Config import Config
from ..core.managers import edit_or_reply
from ..sql_helper.globals import gvarstatus
from . import mention

plugin_category = "البوت"

REPO_URL = "https://github.com/ipmoonml-cmd/mido"
CHANNEL_URL = "https://t.me/Mido"

ABOUT_TEXT = (
    "**⌔∮ بوت Mido يعمل بنجاح 🖤❕**\n"
    f"**   - اصدار التليثون :** `{version.__version__}\n`"
    f"**   - اصدار Mido :** `{zedversion}\n`"
    f"**   - اصدار البايثون :** `{python_version()}\n`"
    f"**   - المستخدم :** {mention}\n"
)

DEFAULT_PIC = "https://telegra.ph/file/4c406eb5e6932d4834947.jpg"


@zedub.tgbot.on(InlineQuery)
async def inline_repo_handler(event):
    builder = event.builder
    result = None
    query = event.text
    if query.startswith("بوت") and event.query.user_id == zedub.uid:
        buttons = [
            [
                Button.url("قنـاة السـورس ⚙️", CHANNEL_URL),
                Button.url("🔗 𝙍𝙀𝙋𝙊 🔗", REPO_URL),
            ]
        ]
        pic = gvarstatus("ALIVE_PIC") or DEFAULT_PIC
        if pic and pic.endswith((".jpg", ".png", "gif", "mp4")):
            result = builder.photo(
                pic,
                text=ABOUT_TEXT,
                buttons=buttons,
                link_preview=False,
            )
        elif pic:
            result = builder.document(
                pic,
                title="Mido - USERBOT",
                text=ABOUT_TEXT,
                buttons=buttons,
                link_preview=False,
            )
        else:
            result = builder.article(
                title="Mido - USERBOT",
                text=ABOUT_TEXT,
                buttons=buttons,
                link_preview=False,
            )
        await event.answer([result] if result else None)


@zedub.zed_cmd(
    pattern=r"بوت$",
    command=("بوت", plugin_category),
    info={
        "header": "لـ عرض معلومات البوت والسورس",
        "الاستخـدام": "{tr}بوت",
    },
)
async def repo(event):
    if event.fwd_from:
        return
    bot_username = Config.TG_BOT_USERNAME
    if event.reply_to_msg_id:
        await event.get_reply_message()
    response = await zedub.inline_query(bot_username, "بوت")
    await response[0].click(event.chat_id)
    await event.delete()
