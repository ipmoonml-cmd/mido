# Mido ®
# Ported from ZED (ZedThon) — كتب وروايات.py
# Relay: sends the book/novel name to the third-party bot @zzzl1lbot
# (id 5039156965) and returns the file it replies with.
# NOTE: upstream also had a third handler (.تحميل) in this file — it is
# NOT ported: its pattern collides with Mido's native .تحميل (التحميل.py).
# No native equivalent in Mido for book/novel download.

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


async def _relay_book(event, query, working_msg):
    chat = "@zzzl1lbot"
    catevent = await edit_or_reply(event, working_msg)
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=5039156965)
            )
            await event.client.send_message(chat, "{}".format(query))
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @zzzl1lbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("I can't find that"):
            await catevent.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)


async def _get_query(event, usage):
    input_str = (event.pattern_match.group(1) or "").strip()
    if not input_str and event.reply_to_msg_id:
        reply = await event.get_reply_message()
        if reply and reply.text:
            input_str = reply.text.strip()
    if not input_str:
        await edit_or_reply(event, usage)
        return None
    return input_str


@zedub.zed_cmd(
    pattern="رواية ?(.*)",
    command=("رواية", plugin_category),
    info={
        "header": "تحميل الروايات (عبر بوت خارجي)",
        "الاستخدام": "{tr}رواية + اسم الرواية",
    },
)
async def _(event):
    if event.fwd_from:
        return
    query = await _get_query(event, "**╮ .رواية + اسـم الروايـة لتحميلـها ...𓅫╰**")
    if query:
        await _relay_book(event, query, "**╮•⎚ جـارِ التحميل ... 🧸🎈**")


@zedub.zed_cmd(
    pattern="كتاب ?(.*)",
    command=("كتاب", plugin_category),
    info={
        "header": "تحميل الكتب (عبر بوت خارجي)",
        "الاستخدام": "{tr}كتاب + اسم الكتاب",
    },
)
async def _(event):
    if event.fwd_from:
        return
    query = await _get_query(event, "**╮ .كتاب + اسـم الكتـاب للتحميـل ...𓅫╰**")
    if query:
        await _relay_book(event, query, "**╮•⎚ جـارِ التحميل ... 🧸🎈**")
