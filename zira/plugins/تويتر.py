# Mido ®
# Ported from ZED (ZedThon) — تويتر.py
# Relay: sends the Twitter/X link to the third-party bot @ZedTwbot
# (id 2007625255) and returns its reply.
# Native equivalent in Mido: .تحميل + الرابط (التحميل.py — yt-dlp).
# NOTE: ZED's reply-based `.تويت` handler was NOT ported — Mido already has
# `.تويت` in افتارات.py (random tweet photo from @twit_selva); the identical
# pattern would have fired both handlers at once. Only `.تويتر <رابط>` is here.

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


async def _get_link(event):
    input_str = (event.pattern_match.group(1) or "").strip()
    if not input_str and event.reply_to_msg_id:
        reply = await event.get_reply_message()
        if reply and reply.text:
            input_str = reply.text.strip()
    return input_str


@zedub.zed_cmd(
    pattern="تويتر ?(.*)",
    command=("تويتر", plugin_category),
    info={
        "header": "تحميل مقاطع الفيديو من تويتر (عبر بوت خارجي)",
        "الاستخدام": "{tr}تويتر + الرابط",
    },
)
async def _(event):
    if event.fwd_from:
        return
    link = await _get_link(event)
    if not link:
        return await edit_or_reply(
            event, "**╮ .تويت بالـرد ﮼؏ الرسالـٓھہ للبحث او .تويتر + الرابـط ...𓅫╰**"
        )
    chat = "@ZedTwbot"
    catevent = await edit_or_reply(event, "**╮•⎚ جـارِ التحميل ... 🧸🎈**")
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=2007625255)
            )
            await event.client.send_message(chat, "{}".format(link))
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @ZedTwbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("I can't find that"):
            await catevent.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
