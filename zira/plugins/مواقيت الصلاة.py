# Mido ®
# Ported from ZED (ZedThon) — مواقيت الصلاة.py
# Relay: sends the country name to the third-party bot @Zelovbot
# (id 900155491) and returns the prayer times it replies with.
# Native equivalent in Mido: .صلاة + العاصمة (الصلاة.py — pray.zone API).

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern="صلوات ?(.*)",
    command=("صلوات", plugin_category),
    info={
        "header": "جلب مواقيت الصلاة لأي دولة (عبر بوت خارجي)",
        "الاستخدام": "{tr}صلوات + اسم الدولة",
        "مثال": "{tr}صلوات اليمن",
    },
)
async def _(event):
    if event.fwd_from:
        return
    input_str = (event.pattern_match.group(1) or "").strip()
    if not input_str and event.reply_to_msg_id:
        reply = await event.get_reply_message()
        if reply and reply.text:
            input_str = reply.text.strip()
    if not input_str:
        return await edit_or_reply(
            event, "**╮ .بـاضافة اسـم الدولـة للامـر للبحث مثـال :  .صلوات اليمن ...𓅫╰**"
        )
    chat = "@Zelovbot"
    catevent = await edit_or_reply(event, "**╮•⎚ جـارِ جـلب مواقيـت الصـلاة ... 🧸🎈**")
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=900155491)
            )
            await event.client.send_message(chat, "{}".format(input_str))
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @Zelovbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("I can't find that"):
            await catevent.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
