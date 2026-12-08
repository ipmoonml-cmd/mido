# Mido ®
# Ported from ZED (ايدي.py) — .رابط الحساب only.
# ZED's .ايدي is covered by Mido's الايدي.py; اايدي.py is the same file with a
# typo'd name and is skipped as a duplicate.
# The handler uses ZED's local get_user_from_event (split on ":" for custom
# link text), copied here as _get_user_permalink to keep the exact behavior.

from telethon.tl.types import MessageEntityMentionName

from . import zedub

from ..core.managers import edit_or_reply

plugin_category = "الادوات"


async def _get_user_permalink(event):
    args = event.pattern_match.group(1).split(":", 1)
    extra = None
    if event.reply_to_msg_id and len(args) != 2:
        previous_message = await event.get_reply_message()
        user_obj = await event.client.get_entity(previous_message.sender_id)
        extra = event.pattern_match.group(1)
    elif len(args[0]) > 0:
        user = args[0]
        if len(args) == 2:
            extra = args[1]
        if user.isnumeric():
            user = int(user)
        if not user:
            await event.edit("اكتب اسم المستخدم أو المعرف أو قم برد على رسالة المستخدم!‌‌")
            return None, None
        if event.message.entities:
            probable_user_mention_entity = event.message.entities[0]
            if isinstance(probable_user_mention_entity, MessageEntityMentionName):
                user_id = probable_user_mention_entity.user_id
                user_obj = await event.client.get_entity(user_id)
                return user_obj, extra
        try:
            user_obj = await event.client.get_entity(user)
        except (TypeError, ValueError) as err:
            await event.edit(str(err))
            return None, None
    else:
        return None, None
    return user_obj, extra


@zedub.zed_cmd(
    pattern=r"رابط الحساب(?: |$)(.*)",
    command=("رابط الحساب", plugin_category),
    info={
        "header": "لـ عرض رابط الحساب",
        "الاستخـدام": [
            "{tr}رابط الحساب (بالرد على المستخدم)",
            "{tr}رابط الحساب @username",
            "{tr}رابط الحساب @username:نص مخصص",
        ],
    },
)
async def permalink(event):
    user, custom = await _get_user_permalink(event)
    if not user:
        return
    if custom:
        await edit_or_reply(
            event, f"** ⪼ رابط الحساب ↫** [{custom}](tg://user?id={user.id}) **𓆰.**"
        )
    else:
        tag = (
            user.first_name.replace("\u2060", "") if user.first_name else user.username
        )
        await edit_or_reply(
            event, f"**⪼ رابط الحساب ↫** [{tag}](tg://user?id={user.id}) **𓆰.**"
        )
