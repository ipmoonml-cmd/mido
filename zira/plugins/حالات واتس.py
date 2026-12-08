# Mido ®
# Ported from ZED (ZedThon) — حالات واتس.py
# Relay: sends the query to the third-party bot @amaterody_bot
# (id 1569771593) and returns the WhatsApp status video it replies with.
# NOTE: upstream pattern was "حالات ?(.*)" — narrowed here to
# "حالات واتس" so it does not double-fire with Mido's own .حالات
# (افتارات.py — random WhatsApp statuses from a channel).
# Related in Mido: .حالات (افتارات.py) — random status, different source.

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern="حالات واتس ?(.*)",
    command=("حالات واتس", plugin_category),
    info={
        "header": "حالات واتس قصيرة (عبر بوت خارجي)",
        "الاستخدام": "{tr}حالات واتس",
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
        input_str = "واتس"
    chat = "@amaterody_bot"
    catevent = await edit_or_reply(event, "**╮•⎚ جـارِ تحميـل حـالات واتـس ...**")
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=1569771593)
            )
            await event.client.send_message(chat, "{}".format(input_str))
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @amaterody_bot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("I can't find that"):
            await catevent.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
