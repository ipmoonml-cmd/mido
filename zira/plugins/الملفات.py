# Mido ®
# Ported from Zed-Thon (الملفات.py).
# Commands: .احصائيات الكروب | .احصائيات العضو
# Adapted: Mido's humanbytes + media_type helpers; .احصائيات العضو
# accepts a user id / username / reply instead of ZED's bare event.sender_id.

from datetime import datetime

from prettytable import PrettyTable
from telethon.tl.types import MessageMediaDocument

from ..core.managers import edit_or_reply
from ..helpers.progress import humanbytes
from ..helpers.tools import media_type
from ..helpers.utils import get_user_from_event
from . import zedub

plugin_category = "المجموعه"

TYPES = [
    "Photo",
    "Audio",
    "Video",
    "Document",
    "Sticker",
    "Gif",
    "Voice",
    "Round Video",
]
MEDIA = ["Photo", "Audio", "Video", "Document", "Sticker", "Gif", "Voice", "Round Video"]


async def _get_stats(event, reply=False):
    reply_msg = await event.get_reply_message() if reply else None
    if reply:
        if reply_msg and reply_msg.sender_id == event.sender_id:
            return "**❈╎احصائيات الرسائل لا تكون للبوت نفسه**"
    chat = await event.get_chat()
    if not chat:
        return "**❈╎لا توجد محادثه**"
    await edit_or_reply(event, "**❈╎تتم المعالجه احصائيات الرسائل ...**")
    start = datetime.now()
    user = (
        await get_user_from_event(event, reply_msg)
        if reply
        else await event.client.get_me()
    )
    if not user:
        return "**❈╎لم اجد المستخدم**"
    chat_id = chat.id
    total_msgs = 0
    total_media = {i: 0 for i in TYPES}
    total_media_size = {i: 0 for i in TYPES}
    total_files = 0
    total_file_size = 0
    async for msg in event.client.iter_messages(chat_id, from_user=user.id):
        total_msgs += 1
        if msg.media:
            media = media_type(msg)
            if media:
                total_media[media] += 1
                if isinstance(msg.media, MessageMediaDocument) and msg.file:
                    file_size = msg.file.size
                    if media in ("Document", "Video", "Audio", "Voice", "Gif"):
                        total_file_size += file_size
                        total_files += 1
                    total_media_size[media] += file_size
    user_name = user.first_name
    taken = str((datetime.now() - start).seconds) + "s"
    output = f"**• احصائيات الرسائل لـ {user_name} في {chat.title} :**\n\n"
    output += f"**⌔╎عدد الرسائل : ** `{total_msgs}`\n\n"
    table = PrettyTable()
    table.field_names = ["الوسائط", "العدد", "الحجم"]
    for media in MEDIA:
        if total_media[media] != 0:
            table.add_row(
                [
                    media,
                    total_media[media],
                    humanbytes(total_media_size[media]),
                ]
            )
    output += f"`{table}`\n"
    output += f"**⌔╎عدد الملفات :** `{total_files}`  **الحجم الكلي :** `{humanbytes(total_file_size)}`\n\n"
    output += f"**⌔╎الوقت المستغرق :** `{taken}`"
    return output


@zedub.zed_cmd(
    pattern=r"احصائيات الكروب$",
    command=("احصائيات الكروب", plugin_category),
    info={
        "header": "لـ عـرض احصائيـات ملفاتـك فـي الكـروب",
        "الاستخـدام": "{tr}احصائيات الكروب",
    },
)
async def stats(event):
    if event.fwd_from:
        return
    output = await _get_stats(event)
    await edit_or_reply(event, output)


@zedub.zed_cmd(
    pattern=r"احصائيات العضو(?: |$)(.*)",
    command=("احصائيات العضو", plugin_category),
    info={
        "header": "لـ عـرض احصائيـات ملفـات عضـو فـي الكـروب",
        "الاستخـدام": "{tr}احصائيات العضو بالـرد ع العضـو او بمعرفـه",
    },
)
async def userstats(event):
    if event.fwd_from:
        return
    reply = await event.get_reply_message()
    output = await _get_stats(event, reply=bool(reply))
    await edit_or_reply(event, output)
