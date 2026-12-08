# Mido ®
# Ported from ZED (ZedThon) — انمي ولد.py
# Relay: sends the query to the third-party bot @ZelTrbot
# (id 1354728480) and returns the boys anime avatar it replies with.
# NOTE: upstream also had a .فيزا handler in this file (fake card data
# via Faker) — NOT ported: Mido already has .فيزا (فحص فيزات.py),
# different behavior, and Faker is not installed.

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern="ولد ?(.*)",
    command=("ولد انمي", plugin_category),
    info={
        "header": "افتارات انمي شباب (عبر بوت خارجي)",
        "الاستخدام": "{tr}ولد انمي",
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
            event, "**╮ . اكثـر مـن 1000 افتـارات انمـي شبـاب ممطـروقـه.. ارسـل .ولد انمي 𓅫╰**"
        )
    chat = "@ZelTrbot"
    catevent = await edit_or_reply(event, "**╮•⎚ جـارِ تحميـل الافتـار ...**")
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=1354728480)
            )
            await event.client.send_message(chat, "{}".format(input_str))
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @ZelTrbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("I can't find that"):
            await catevent.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
