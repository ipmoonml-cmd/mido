# Mido - Mido
# Copyright (C) 2022 Mido . All Rights Reserved
#
# This file is a part of < https://github.com/Mido/Mido/ >
# PLease read the GNU Affero General Public License in
# <https://www.github.com/Mido/Mido/blob/master/LICENSE/>.

"""اوامر الحساب — الكتم المحلي، سجل المعرفات، المرفوضين."""

import asyncio

from telethon import functions
from telethon.errors.rpcerrorlist import YouBlockedUserError
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.functions.contacts import UnblockRequest as unblock
from telethon.tl.types import ChatBannedRights
from telethon.utils import get_display_name

from . import BOTLOG, BOTLOG_CHATID, zedub
from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply
from ..helpers import get_user_from_event, sanga_seperator
from ..helpers.utils import _format
from ..sql_helper import global_list as sqllist
from ..sql_helper.mute_sql import is_muted, mute, unmute

plugin_category = "الحساب"
LOGS = logging.getLogger(__name__)

zel_dev = (8737160202, 8767167097, 9071298105)

MUTE_RIGHTS = ChatBannedRights(until_date=None, send_messages=True)
UNMUTE_RIGHTS = ChatBannedRights(until_date=None, send_messages=False)


@zedub.zed_cmd(
    pattern=r"المعرفات(?:\s|$)([\s\S]*)",
    command=("المعرفات", plugin_category),
    info={
        "header": "To get username history of the user.",
        "الاستخـدام": ["{tr}المعرفات <username/userid/reply>"],
    },
)
async def _(event):
    "To get username history."
    if not event.pattern_match.group(1) and not event.reply_to_msg_id:
        return await edit_delete(
            event,
            "**- بالـرد ع الشخص او باضافة معـرف/ايـدي الشخـص للامـر**",
        )
    user, _ = await get_user_from_event(event)
    if not user:
        return
    uid = user.id
    chat = "@SangMata_beta_bot"
    zedevent = await edit_or_reply(event, "**⎉╎جـارِ الكشـف ...**")
    async with event.client.conversation(chat) as conv:
        try:
            await conv.send_message(f"{uid}")
        except YouBlockedUserError:
            await zedub(unblock("SangMata_beta_bot"))
            await conv.send_message(f"{uid}")
        responses = []
        while True:
            try:
                response = await conv.get_response(timeout=2)
            except asyncio.TimeoutError:
                break
            responses.append(response.text)
        await event.client.send_read_acknowledge(conv.chat_id)
    if not responses:
        return await edit_delete(zedevent, "**- الامـر في وضع الصيانه حاليـاً ...**")
    if any("No data available" in r for r in responses):
        return await edit_delete(
            zedevent, "**⎉╎المستخدم ليس لديه أي سجل معرفات بعـد ...**"
        )
    _, usernames = await sanga_seperator(responses)
    if not usernames:
        return await edit_delete(
            zedevent, "**⎉╎المستخدم ليس لديه أي سجل معرفات بعـد ...**"
        )
    sandy = None
    for i in usernames:
        if sandy:
            await event.reply(i, parse_mode=_format.parse_pre)
        else:
            sandy = True
            await zedevent.edit(i, parse_mode=_format.parse_pre)


@zedub.zed_cmd(
    pattern=r"مرفوض$",
    command=("مرفوض", plugin_category),
    info={
        "header": "To list pmpermit-rejected and blocked users.",
        "الاستخـدام": ["{tr}مرفوض"],
    },
)
async def _(event):
    "To list rejected/blocked users. Display only, changes nothing."
    text = "**- قائمـة المرفـوضيـن / المحظـورين :**\n\n"
    # 1) users pmpermit itself rejected for spam (pmspam list)
    spam_ids = sqllist.get_collection_list("pmspam")
    if spam_ids:
        text += "**⎉╎مرفـوضيـن مـن حمايـة الخـاص (سبـام) :**\n"
        for uid in sorted(spam_ids):
            try:
                u = await event.client.get_entity(int(uid))
                text += f"**•** {_format.mentionuser(get_display_name(u), u.id)} — `{u.id}`\n"
            except Exception:
                text += f"**•** [{uid}](tg://user?id={uid}) — `{uid}`\n"
        text += "\n"
    else:
        text += "**⎉╎مرفـوضيـن مـن حمايـة الخـاص (سبـام) : لا يـوجـد**\n\n"
    # 2) users blocked on the account (Telegram block list)
    try:
        result = await event.client(
            functions.contacts.GetBlockedRequest(offset=0, limit=1000000)
        )
        blocked = [u for u in result.users if not u.bot]
    except Exception as e:
        LOGS.info(str(e))
        blocked = None
    if blocked:
        text += "**⎉╎المحظـورين مـن حسـابك (بلـوك) :**\n"
        for u in blocked:
            username = f"@{u.username}" if u.username else "لا يـوجـد"
            text += f"**•** {_format.mentionuser(u.first_name, u.id)} — `{u.id}` — {username}\n"
    elif blocked is not None:
        text += "**⎉╎المحظـورين مـن حسـابك (بلـوك) : لا يـوجـد**\n"
    else:
        text += "**⎉╎المحظـورين مـن حسـابك (بلـوك) : تعـذر الجلـب**\n"
    await edit_or_reply(event, text)


@zedub.zed_cmd(
    pattern=r"كتم(?:\s|$)([\s\S]*)",
    command=("كتم", plugin_category),
    info={
        "header": "To mute user in the current group only.",
        "الاستخـدام": ["{tr}كتم <username/reply/userid> <reason (optional)>"],
    },
    groups_only=True,
)
async def _(event):
    "To mute user in the current group."
    user, reason = await get_user_from_event(event)
    if not user:
        return
    if user.id == zedub.uid:
        return await edit_delete(event, "**- عــذࢪاً .. لايمكــنك كتــم نفســك ؟!**")
    if user.id in zel_dev:
        return await edit_delete(event, "**- عــذࢪاً .. لايمكــنك كتــم احـد المطـورين ؟!**")
    if is_muted(user.id, event.chat_id):
        return await edit_or_reply(
            event,
            f"**⎉╎المستخـدم**  {_format.mentionuser(user.first_name, user.id)} \n**⎉╎مڪتوم سابقـاً بهـذه المجمـوعـة**",
        )
    zedevent = await edit_or_reply(event, "**╮ ❐... جـاࢪِ الكتــم ...❏╰**")
    try:
        await event.client(EditBannedRequest(event.chat_id, user.id, MUTE_RIGHTS))
    except Exception as e:
        return await zedevent.edit(f"**⪼ ليست لدي صلاحيـات كافيـه في هـذه المجمـوعـة**\n`{e}`")
    try:
        mute(user.id, event.chat_id)
    except Exception as e:
        return await edit_or_reply(event, f"**- خطـأ :**\n`{e}`")
    if reason:
        await zedevent.edit(
            f"**⎉╎المستخـدم :** {_format.mentionuser(user.first_name, user.id)}\n\n**⎉╎تم كتمــه بهـذه المجمـوعـة .. بنجــاح ✓**\n**⎉╎السـبب :** {reason}"
        )
    else:
        await zedevent.edit(
            f"**⎉╎المستخـدم :** {_format.mentionuser(user.first_name, user.id)}\n\n**⎉╎تم كتمــه بهـذه المجمـوعـة .. بنجــاح ✓**"
        )
    if BOTLOG:
        await event.client.send_message(
            BOTLOG_CHATID,
            "#الكتــم\n"
            f"**- الشخـص :** {_format.mentionuser(user.first_name, user.id)} \n"
            f"**- الدردشــه :** {get_display_name(await event.get_chat())}(`{event.chat_id}`)",
        )


@zedub.zed_cmd(
    pattern=r"الغاء كتم(?:\s|$)([\s\S]*)",
    command=("الغاء كتم", plugin_category),
    info={
        "header": "To unmute user in the current group only.",
        "الاستخـدام": ["{tr}الغاء كتم <username/reply/userid>"],
    },
    groups_only=True,
)
async def _(event):
    "To unmute user in the current group."
    user, reason = await get_user_from_event(event)
    if not user:
        return
    if not is_muted(user.id, event.chat_id):
        return await edit_or_reply(
            event,
            f"**⎉╎المستخـدم :** {_format.mentionuser(user.first_name, user.id)}\n\n**⎉╎غيـر مكتـوم بهـذه المجمـوعـة ✓**",
        )
    zedevent = await edit_or_reply(event, "**╮ ❐... جـاࢪِ الغـاء الكتــم ...❏╰**")
    try:
        await event.client(EditBannedRequest(event.chat_id, user.id, UNMUTE_RIGHTS))
    except Exception as e:
        return await zedevent.edit(f"**- خطـأ :**\n`{e}`")
    try:
        unmute(user.id, event.chat_id)
    except Exception as e:
        return await edit_or_reply(event, f"**- خطـأ :**\n`{e}`")
    if reason:
        await zedevent.edit(
            f"**⎉╎المستخـدم :** {_format.mentionuser(user.first_name, user.id)}\n\n**⎉╎تم الغـاء كتمــه بهـذه المجمـوعـة .. بنجــاح ✓**\n**⎉╎السـبب :** {reason}"
        )
    else:
        await zedevent.edit(
            f"**⎉╎المستخـدم :** {_format.mentionuser(user.first_name, user.id)}\n\n**⎉╎تم الغـاء كتمــه بهـذه المجمـوعـة .. بنجــاح ✓**"
        )
    if BOTLOG:
        await event.client.send_message(
            BOTLOG_CHATID,
            "#الغــاء_الكتــم\n"
            f"**- الشخـص :** {_format.mentionuser(user.first_name, user.id)} \n"
            f"**- الدردشــه :** {get_display_name(await event.get_chat())}(`{event.chat_id}`)",
        )
