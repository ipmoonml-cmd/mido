# Mido ®
# Ported from ZED (ZedThon) — تيك توك.py
# Relay: forwards the replied TikTok link to the third-party bot
# @downloader_tiktok_bot (id 1332941342) and returns its reply.
# Native equivalent in Mido: .تيك + الرابط (tiktok.py — yt-dlp)
# and .تحميل + الرابط (التحميل.py — yt-dlp).

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern="تيكتوك$",
    command=("تيكتوك", plugin_category),
    info={
        "header": "تحميل مقاطع الفيديو من تيك توك (عبر بوت خارجي)",
        "الاستخدام": "{tr}تيكتوك بالرد على الرابط",
    },
)
async def _(event):
    if event.fwd_from:
        return
    reply_message = await event.get_reply_message()
    if not reply_message or not reply_message.text:
        await edit_or_reply(event, "**```بالـرد على الرابـط حمبـي 🧸🎈```**")
        return
    chat = "@downloader_tiktok_bot"
    catevent = await edit_or_reply(
        event, "**╮ ❐ جـارِ التحميـل من تيـك تـوك انتظـر قليلاً  ▬▭... 𓅫╰**"
    )
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=1332941342)
            )
            await event.client.forward_messages(chat, reply_message)
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**❈╎تحـقق من انـك لم تقـم بحظـر البوت @downloader_tiktok_bot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("\x1a\x1a"):
            await catevent.edit("**🤨💔...؟**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
