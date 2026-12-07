# Mido ®
# Ported from Zed-Thon (النشر التلقائي.py).
# Commands: .نشر_تلقائي | .ايقاف_النشر + auto-forward listener.
# Adapted: Mido's zira/sql_helper/autopost_sql (same API as ZED's);
# incoming handler registered via @zedub.zed_cmd(incoming=True),
# channels only, replaces ZED's bot.send_message with event.client.

from ..core.managers import edit_delete, edit_or_reply
from ..sql_helper.autopost_sql import (
    add_post,
    get_all_post,
    is_post,
    remove_post,
)
from . import zedub

plugin_category = "المجموعه"


@zedub.zed_cmd(
    pattern=r"نشر_تلقائي$",
    command=("نشر_تلقائي", plugin_category),
    info={
        "header": "لـ تفعيـل النشـر التلقائـي مـن القنـاة الحاليـة",
        "الاستخـدام": "{tr}نشر_تلقائي داخل قناة",
    },
)
async def autopost(event):
    if event.fwd_from:
        return
    chat = await event.get_chat()
    if not event.is_channel:
        return await edit_delete(event, "**❈╎هذا الامر يعمل في القنوات فقط**", time=5)
    if is_post(str(chat.id), str(event.chat_id)):
        return await edit_delete(event, "**❈╎النشر التلقائي مفعل بالفعل هنا**", time=5)
    add_post(str(chat.id), str(event.chat_id))
    await edit_or_reply(
        event,
        f"**❈╎تم تفعيل النشر التلقائي من قناة {chat.title} الى هذه المجموعه**",
    )


@zedub.zed_cmd(
    pattern=r"ايقاف_النشر$",
    command=("ايقاف_النشر", plugin_category),
    info={
        "header": "لـ ايقـاف النشـر التلقائـي مـن القنـاة الحاليـة",
        "الاستخـدام": "{tr}ايقاف_النشر داخل قناة",
    },
)
async def stopautopost(event):
    if event.fwd_from:
        return
    chat = await event.get_chat()
    if not event.is_channel:
        return await edit_delete(event, "**❈╎هذا الامر يعمل في القنوات فقط**", time=5)
    if not is_post(str(chat.id), str(event.chat_id)):
        return await edit_delete(event, "**❈╎النشر التلقائي غير مفعل هنا**", time=5)
    remove_post(str(chat.id), str(event.chat_id))
    await edit_or_reply(
        event, f"**❈╎تم ايقاف النشر التلقائي من قناة {chat.title}**"
    )


@zedub.zed_cmd(incoming=True)
async def autopost_forward(event):
    if event.fwd_from or not event.is_channel:
        return
    for post in get_all_post(str(event.chat_id)):
        await event.client.send_message(post.chat_id, event.message)
