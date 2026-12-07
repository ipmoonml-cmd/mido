# Mido ®
# Ported from Zed-Thon (افاتار.py).
# Command: .افاتار [n|الكل] — send a replied user's (or current chat's)
# profile photos.
# Fixes vs upstream: `edit_delere` typo -> edit_delete; IndexError when
# the command is used with no argument and no reply; empty photo list
# is now handled instead of crashing.

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import get_user_from_event
from . import zedub

plugin_category = "الادوات"


@zedub.zed_cmd(
    pattern=r"افاتار(?: |$)(.*)",
    command=("افاتار", plugin_category),
    info={
        "header": "لـ جلـب صـور البروفايـل لمستخـدم او للمحادثـة",
        "الاستخـدام": "{tr}افاتار [رقم|الكل] بالـرد ع المستخـدم",
    },
)
async def avatar(event):
    if event.fwd_from:
        return
    reply = await event.get_reply_message()
    user, _ = await get_user_from_event(event)
    if reply:
        target = reply.sender_id
    elif user:
        target = user.id
    else:
        target = event.chat_id
    arg = (event.pattern_match.group(1) or "").strip()
    limit = None
    if arg:
        if arg in ("الكل", "all"):
            limit = None
        elif arg.isdigit():
            limit = int(arg)
        else:
            return await edit_delete(event, "**❈╎اكتب رقما او `الكل`**", time=5)
    msg = await edit_or_reply(event, "**⌔∮ جاري جلب الصور…**")
    photos = await event.client.get_profile_photos(target, limit=limit)
    if not photos:
        return await edit_delete(event, "**❈╎لا توجد صور بروفايل**", time=5)
    await event.client.send_file(
        event.chat_id,
        photos,
        caption=f"**⌔╎عدد الصور :** `{len(photos)}`",
        reply_to=event.id,
    )
    await msg.delete()
