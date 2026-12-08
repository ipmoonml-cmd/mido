# Mido ®
# Ported from ZED (ZedThon) — ساوند كلاود.py
# Relay: .ساوند forwards the replied SoundCloud link to the third-party
# bot @DeezerMusicBot (id 595898211); .كلود searches it via inline query.
# Native equivalent in Mido: .تحميل + الرابط (التحميل.py — yt-dlp).

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern="ساوند$",
    command=("ساوند", plugin_category),
    info={
        "header": "تحميل من ساوند كلاود (عبر بوت خارجي)",
        "الاستخدام": "{tr}ساوند بالرد على الرابط",
    },
)
async def _(event):
    if event.fwd_from:
        return
    reply_message = await event.get_reply_message()
    if not reply_message or not reply_message.text:
        await edit_or_reply(event, "**```بالـرد على الرابـط حمبـي 🧸🎈```**")
        return
    chat = "@DeezerMusicBot"
    catevent = await edit_or_reply(
        event, "**╮ ❐ جـارِ التحميـل من سـاوند كـلاود انتظـر قليلاً  ▬▭... 𓅫╰**"
    )
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=595898211)
            )
            await event.client.forward_messages(chat, reply_message)
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**❈╎تحـقق من انـك لم تقـم بحظـر البوت @DeezerMusicBot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("\x1a\x1a"):
            await catevent.edit("**🤨💔...؟**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)


@zedub.zed_cmd(
    pattern="كلود ?(.*)",
    command=("كلود", plugin_category),
    info={
        "header": "بحث وتحميل الاغاني من ساوند كلاود (عبر بوت خارجي)",
        "الاستخدام": "{tr}كلود + اسم الاغنيه",
    },
)
async def _(event):
    if event.fwd_from:
        return
    zedr = event.pattern_match.group(1)
    zelzal = "@DeezerMusicBot"
    if event.reply_to_msg_id:
        await event.get_reply_message()
    tap = await event.client.inline_query(zelzal, zedr)
    await tap[0].click(event.chat_id)
    await event.delete()
