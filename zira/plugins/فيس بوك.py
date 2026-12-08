# Mido ®
# Ported from ZED (ZedThon) — فيس بوك.py
# Relay: sends the Facebook link to the third-party bot @ZedFbbot
# (id 2020381350) and returns its reply.
# Native equivalent in Mido: .تحميل + الرابط (التحميل.py — yt-dlp).

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


async def _relay_facebook(event, link):
    chat = "@ZedFbbot"
    catevent = await edit_or_reply(event, "**╮•⎚ جـارِ التحميل ... 🧸🎈**")
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=2020381350)
            )
            await event.client.send_message(chat, "{}".format(link))
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @ZedFbbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("I can't find that"):
            await catevent.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)


async def _get_link(event):
    input_str = (event.pattern_match.group(1) or "").strip()
    if not input_str and event.reply_to_msg_id:
        reply = await event.get_reply_message()
        if reply and reply.text:
            input_str = reply.text.strip()
    return input_str


@zedub.zed_cmd(
    pattern="فيسبوك ?(.*)",
    command=("فيسبوك", plugin_category),
    info={
        "header": "تحميل مقاطع الفيديو من فيس بوك (عبر بوت خارجي)",
        "الاستخدام": "{tr}فيسبوك + الرابط",
    },
)
async def _(event):
    if event.fwd_from:
        return
    link = await _get_link(event)
    if not link:
        return await edit_or_reply(
            event, "**╮ .فيس بالـرد ﮼؏ الرسالـٓھہ للبحث او .فيسبوك + الرابـط ...𓅫╰**"
        )
    await _relay_facebook(event, link)


@zedub.zed_cmd(
    pattern="فيس$",
    command=("فيس", plugin_category),
    info={
        "header": "تحميل مقاطع الفيديو من فيس بوك (عبر بوت خارجي)",
        "الاستخدام": "{tr}فيس بالرد على الرابط",
    },
)
async def _(event):
    if event.fwd_from:
        return
    reply_message = await event.get_reply_message()
    if not reply_message or not reply_message.text:
        await edit_or_reply(event, "**بالـرد على الرابـط حمبـي 🧸🎈**")
        return
    chat = "@ZedFbbot"
    catevent = await edit_or_reply(event, "**╮•⎚ جـارِ التحميل ... 🧸🎈**")
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=2020381350)
            )
            await event.client.forward_messages(chat, reply_message)
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @ZedFbbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("\x1a\x1a"):
            await catevent.edit("**🤨💔...؟**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
