# Mido ®
# Ported from ZED (ZedThon) — سناب شات.py
# Relay: forwards the replied Snapchat link to the third-party bot
# @zzzllbbot (id 5007959167) and returns whatever it replies with.
# Native equivalent in Mido: .تحميل + الرابط (التحميل.py — yt-dlp).

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern="سناب$",
    command=("سناب", plugin_category),
    info={
        "header": "تحميل مقاطع الفيديو من سناب شات (عبر بوت خارجي)",
        "الاستخدام": "{tr}سناب بالرد على الرابط",
    },
)
async def _(event):
    if event.fwd_from:
        return
    reply_message = await event.get_reply_message()
    if not reply_message or not reply_message.text:
        await edit_or_reply(event, "**```بالـرد على الرابـط حمبـي 🧸🎈```**")
        return
    chat = "@zzzllbbot"
    catevent = await edit_or_reply(
        event, "**╮ ❐ جـارِ التحميـل من سنـاب شـات انتظـر قليلاً  ▬▭... 𓅫╰**"
    )
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=5007959167)
            )
            await event.client.forward_messages(chat, reply_message)
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**❈╎تحـقق من انـك لم تقـم بحظـر البوت @zzzllbbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("\x1a\x1a"):
            await catevent.edit("**🤨💔...؟**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
