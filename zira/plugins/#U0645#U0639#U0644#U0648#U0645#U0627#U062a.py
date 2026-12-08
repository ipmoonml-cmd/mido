# Mido ®
# Ported from ZED (معلومات.py).
# Commands: .قنواتي, .كروباتي

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "المجموعه"

import time

from telethon.tl.custom import Dialog
from telethon.tl.types import Channel, Chat, User

# =========================================================== #
#                           STRINGS                           #
# =========================================================== #
STAT_INDICATION = "**⌔∮ يتم جمع معلومات حسابك. **"
CHANNELS_STR = "**💡⪼ قائمـه بجميـع القنوات التي أنت متواجـد :**\n\n"
CHANNELS_ADMINSTR = "**💡⪼ قائمـه بجميـع القنوات التي أنت مشـرف فيها :**\n\n"
CHANNELS_OWNERSTR = "**💡⪼ قائمـه بجميـع القنوات التي أنت مالك فيها :**\n\n"
GROUPS_STR = "**🏮⪼ قائمـه بجميـع الكـروبات التي أنت متواجـد فيها :**\n\n"
GROUPS_ADMINSTR = "**🏮⪼ قائمـه بجميـع الكـروبات التي أنت مشـرف فيها :**\n\n"
GROUPS_OWNERSTR = "**🏮⪼ قائمـه بجميـع الكـروبات التي أنت مالك فيها :**\n\n"
# =========================================================== #
#                                                             #
# =========================================================== #

def inline_mention(user):
    full_name = user_full_name(user) or "No Name"
    return f"[{full_name}](tg://user?id={user.id})"

def user_full_name(user):
    names = [user.first_name, user.last_name]
    names = [i for i in list(names) if i]
    return " ".join(names)

@zedub.zed_cmd(
    pattern=r"قنواتي (عام|مشرف)$",
    command=("قنواتي", plugin_category),
    info={"header": "لـ قنواتي", "الاستخـدام": "{tr}قنواتي"},
)
async def stats(event):
    if event.fwd_from:
        return
    icscmd = event.pattern_match.group(1)
    icsevent = await edit_or_reply(event, STAT_INDICATION)
    start_time = time.time()
    hi = []
    hica = []
    hico = []
    async for dialog in event.client.iter_dialogs():
        entity = dialog.entity
        if isinstance(entity, Channel) and entity.broadcast:
            hi.append([entity.title, entity.id])
            if entity.creator or entity.admin_rights:
                hica.append([entity.title, entity.id])
            if entity.creator:
                hico.append([entity.title, entity.id])
    if icscmd == "عام":
        output = CHANNELS_STR
        for k, i in enumerate(hi, start=1):
            output += f"{k} .) [{i[0]}](https://t.me/c/{i[1]}/1)\n"
        caption = CHANNELS_STR
    elif icscmd == "مشرف":
        output = CHANNELS_ADMINSTR
        for k, i in enumerate(hica, start=1):
            output += f"{k} .) [{i[0]}](https://t.me/c/{i[1]}/1)\n"
        caption = CHANNELS_ADMINSTR
    stop_time = time.time() - start_time
    output += f"\n**⪼ الوقت المستغرق : ** {stop_time:.02f}ثانيه"
    try:
        await icsevent.edit(output)
    except Exception:
        await edit_or_reply(
            icsevent,
            output,
            caption=caption,
        )

@zedub.zed_cmd(
    pattern=r"كروباتي (عام|مشرف)$",
    command=("كروباتي", plugin_category),
    info={"header": "لـ كروباتي", "الاستخـدام": "{tr}كروباتي"},
)
async def stats(event):
    if event.fwd_from:
        return
    icscmd = event.pattern_match.group(1)
    icsevent = await edit_or_reply(event, STAT_INDICATION)
    start_time = time.time()
    hi = []
    higa = []
    higo = []
    async for dialog in event.client.iter_dialogs():
        entity = dialog.entity
        if isinstance(entity, Channel) and entity.broadcast:
            continue
        elif (
            isinstance(entity, Channel)
            and entity.megagroup
            or not isinstance(entity, Channel)
            and not isinstance(entity, User)
            and isinstance(entity, Chat)
        ):
            hi.append([entity.title, entity.id])
            if entity.creator or entity.admin_rights:
                higa.append([entity.title, entity.id])
            if entity.creator:
                higo.append([entity.title, entity.id])
    if icscmd == "عام":
        output = GROUPS_STR
        for k, i in enumerate(hi, start=1):
            output += f"{k} .) [{i[0]}](https://t.me/c/{i[1]}/1)\n"
        caption = GROUPS_STR
    elif icscmd == "مشرف":
        output = GROUPS_ADMINSTR
        for k, i in enumerate(higa, start=1):
            output += f"{k} .) [{i[0]}](https://t.me/c/{i[1]}/1)\n"
        caption = GROUPS_ADMINSTR
    stop_time = time.time() - start_time
    output += f"\n**⪼ الوقت المستغرق : ** {stop_time:.02f}s"
    try:
        await icsevent.edit(output)
    except Exception:
        await edit_or_reply(
            icsevent,
            output,
            caption=caption,
        )

