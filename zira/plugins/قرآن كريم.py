# Mido ®
# Ported from ZED (ZedThon) — قرآن كريم.py
# Relay: sends "القارئ || السورة" to the third-party bot @BBBllbot
# (id 2125397049) and returns the surah audio it replies with.
# No native equivalent in Mido.

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern="قرآن ?(.*)",
    command=("قرآن", plugin_category),
    info={
        "header": "تحميل سور القرآن الكريم (عبر بوت خارجي)",
        "الاستخدام": "{tr}قرآن + اسم القارئ + || + اسم السورة",
        "مثال": "{tr}قرآن السديس || الكوثر",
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
            event,
            "**╮ .بـاضافة اسـم القارئ + || + اسم السورة للامـر للبحث مثـال :  .قرآن السديس || الكوثر .. القراء هم عبدالصمد - الشاطري - المنشاوي - المعيقلي - الكوشي - الغامدي - الدوسري - الدوكالي - العجمي - العباد𓅫╰**",
        )
    chat = "@BBBllbot"
    catevent = await edit_or_reply(event, "**╮•⎚ جـارِ تحميـل السـورة ... 🧸🎈**")
    async with event.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=2125397049)
            )
            await event.client.send_message(chat, "{}".format(input_str))
            response = await response
            await event.client.send_read_acknowledge(conv.chat_id)
        except YouBlockedUserError:
            await catevent.edit(
                "**╮•⎚ تحـقق من انـك لم تقـم بحظر البوت @BBBllbot .. ثم اعـد استخدام الامـر ...🤖♥️**"
            )
            return
        if response.text.startswith("I can't find that"):
            await catevent.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
        else:
            await catevent.delete()
            await event.client.send_message(event.chat_id, response.message)
