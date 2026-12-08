# Mido ®
# Ported from ZED (ZedThon) — اقتباس.py
# .q / .rq: local PIL quote-sticker renderer. Mido already ships the
# renderer as zira/helpers/qhelper.py (process/drawer) plus
# convert_tosticker in zira/helpers/functions/imgtools.py — both are
# imported LAZILY inside the handlers, so a missing Pillow/fontTools
# gives a clear error at command time instead of a load crash.
# .ستكر: relay to the third-party bot @QuotLyBot (id 1031952739).
# FIXES (missing names, load/runtime): upstream used undefined helpers
# `eor`/`ed` and `event.client` inside the .q/.rq handlers (NameError) —
# replaced with Mido's edit_or_reply/edit_delete and `e.client`;
# upstream `reply.forward.sender` does not exist in this Telethon
# version (MessageFwdHeader has no .sender) — resolved via
# reply.fwd_from.from_id with fallback to reply.sender.

import os

from telethon import events
from telethon.errors.rpcerrorlist import YouBlockedUserError

from . import reply_id, zedub
from ..core.managers import edit_delete, edit_or_reply

plugin_category = "الادوات"

Quotly = [
    "**⌔╎اهلا -** {} **قم برد على الرساله**",
    "**⌔╎اهلا -** {} **التنسيق غير مدعوم**",
    "**⌔╎جاري المعـالجه….**",
    "**⌔╎قم بالرد على الرساله او قم بوضع النص قرب الامر**",
    "**⌔╎اهلا -** {} **خطا في بناء الامر**",
    "**⌔╎يرجى الغاء الحظر من البوت ~** @quotlybot",
]


async def _mention(event):
    me = await event.client.get_me()
    name = me.first_name or "Mido"
    return "[{}](tg://user?id={})".format(name, me.id)


def _load_renderer():
    """Lazily import the local PIL quote renderer.

    Returns (process, convert_tosticker) or (None, error).
    """
    try:
        from ..helpers.qhelper import process

        from . import convert_tosticker

        return process, convert_tosticker
    except ImportError as exc:
        return None, exc


async def _quote_user(event, reply):
    user = reply.sender
    if reply.fwd_from and getattr(reply.fwd_from, "from_id", None):
        try:
            user = await event.client.get_entity(reply.fwd_from.from_id)
        except Exception:
            user = reply.sender
    return user


async def _make_quote(event, reply, repliedreply):
    process, convert_tosticker = _load_renderer()
    if process is None:
        return None, (
            "**⌔╎تعذر تحميل محرك الاقتباس (Pillow/fontTools غير متوفرة)**\n"
            f"`{convert_tosticker}`"
        )
    fetchmsg = reply.message
    user = await _quote_user(event, reply)
    res, icsmsg = await process(fetchmsg, user, event.client, reply, repliedreply)
    if not res:
        return None, None
    outfi = os.path.join("./temp", "sticker.png")
    icsmsg.save(outfi)
    endfi = convert_tosticker(outfi)
    return endfi, None


@zedub.zed_cmd(
    pattern="q(?: |$)(.*)",
    command=("q", plugin_category),
    info={
        "header": "تحويل رسالة إلى ملصق مقتبس",
        "الاستخدام": "{tr}q بالرد على رسالة",
    },
)
async def _(e):
    if e.fwd_from:
        return
    reply = await e.get_reply_message()
    if not reply:
        await edit_or_reply(e, Quotly[0].format(await _mention(e)))
        return
    doc = getattr(reply.media, "document", None)
    if doc and "mp4" in (doc.mime_type or ""):
        await edit_or_reply(e, Quotly[1].format(await _mention(e)))
        return
    ie = await edit_or_reply(e, Quotly[2])
    endfi, err = await _make_quote(e, reply, None)
    if err:
        await ie.edit(err)
        return
    if not endfi:
        await ie.delete()
        return
    await e.client.send_file(e.chat_id, endfi, reply_to=reply)
    await ie.delete()
    os.remove(endfi)


@zedub.zed_cmd(
    pattern="rq(?: |$)(.*)",
    command=("rq", plugin_category),
    info={
        "header": "تحويل رسالة مع الرسالة التي ردت عليها إلى ملصق مقتبس",
        "الاستخدام": "{tr}rq بالرد على رسالة",
    },
)
async def _(e):
    if e.fwd_from:
        return
    reply = await e.get_reply_message()
    if not reply:
        await edit_or_reply(e, Quotly[0].format(await _mention(e)))
        return
    doc = getattr(reply.media, "document", None)
    if doc and "mp4" in (doc.mime_type or ""):
        await edit_or_reply(e, Quotly[1].format(await _mention(e)))
        return
    ie = await edit_or_reply(e, Quotly[2])
    repliedreply = await reply.get_reply_message()
    endfi, err = await _make_quote(e, reply, repliedreply)
    if err:
        await ie.edit(err)
        return
    if not endfi:
        await ie.delete()
        return
    await e.client.send_file(e.chat_id, endfi, reply_to=reply)
    await ie.delete()
    os.remove(endfi)


@zedub.zed_cmd(
    pattern="ستكر(?: |$)(.*)",
    command=("ستكر", plugin_category),
    info={
        "header": "صنع ملصق مقتبس من رسالة (عبر بوت خارجي)",
        "الاستخدام": "{tr}ستكر بالرد على رسالة",
    },
)
async def _(e):
    if e.fwd_from:
        return
    reply_to = await reply_id(e)
    input_str = e.pattern_match.group(1)
    reply = await e.get_reply_message()
    message = ""
    messages_id = []
    if reply:
        if input_str and input_str.isnumeric():
            messages_id.append(reply.id)
            async for message in e.client.iter_messages(
                e.chat_id,
                limit=(int(input_str) - 1),
                offset_id=reply.id,
                reverse=True,
            ):
                if message.id != e.id:
                    messages_id.append(message.id)
        elif input_str:
            message = input_str
        else:
            messages_id.append(reply.id)
    elif input_str:
        message = input_str
    else:
        return await edit_delete(e, Quotly[3])
    chat = "@QuotLyBot"
    ie = await edit_or_reply(e, Quotly[2])
    async with e.client.conversation(chat) as conv:
        try:
            response = conv.wait_event(
                events.NewMessage(incoming=True, from_users=1031952739)
            )
            if messages_id != []:
                await e.client.forward_messages(chat, messages_id, e.chat_id)
            elif message != "":
                await e.client.send_message(conv.chat_id, message)
            else:
                return await edit_delete(ie, Quotly[4].format(await _mention(e)))
            response = await response
        except YouBlockedUserError:
            await ie.edit(Quotly[5])
            return
        await e.client.send_read_acknowledge(conv.chat_id)
        await ie.delete()
        await e.client.send_message(e.chat_id, response.message, reply_to=reply_to)
