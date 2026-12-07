# Mido ®
# Ported from Zed-Thon (Admin/الادمن مؤقت.py).
# Commands: .اكتم <time> [reason] | .احظر <time> [reason] — timed mute / ban.
# Adapted: Mido's extract_time, get_user_from_event, _format.mentionuser,
# BOTLOG. Fix vs upstream: `icsw` typo in the tmute except branch
# (NameError) -> icse. Mido's zed_cmd replaces bot.on(admin_cmd/sudo_cmd).

from telethon.errors import BadRequestError
from telethon.errors.rpcerrorlist import UserAdminInvalidError, UserIdInvalidError
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.types import ChatBannedRights

from ..core.managers import edit_or_reply
from ..helpers.functions.utils import extract_time
from ..helpers.utils import _format, get_user_from_event
from . import BOTLOG, BOTLOG_CHATID, zedub

plugin_category = "الادمن"

NO_ADMIN = "⪼ **أنا لست مشرف هنا!!** 𓆰."
NO_PERM = "⪼ **ليس لدي أذونات كافية!** 𓆰."


async def _check_admin(event):
    chat = await event.get_chat()
    admin = chat.admin_rights
    creator = chat.creator
    if not admin and not creator:
        await edit_or_reply(event, NO_ADMIN)
        return False
    return True


@zedub.zed_cmd(
    pattern=r"اكتم(?: |$)(.*)",
    command=("اكتم", plugin_category),
    info={
        "header": "لـ كتـم عضـو لمـدة محـددة",
        "الاستخـدام": "{tr}اكتم <الوقت><s/m/h/d/w> [السبب] بالـرد ع العضـو",
    },
)
async def tmuter(event):
    if event.fwd_from:
        return
    if not await _check_admin(event):
        return
    icse = await edit_or_reply(event, "╮ ❐ جـاري الڪتم 𓅫╰")
    user, reason = await get_user_from_event(event, icse)
    if not user:
        return
    if reason:
        reason = reason.split(" ", 1)
        hmm = len(reason)
        icst = reason[0]
        reason = reason[1] if hmm == 2 else None
    else:
        await icse.edit("you haven't mentioned time, check `.info tadmin`")
        return
    self_user = await event.client.get_me()
    itime = await extract_time(event, icst)
    if not itime:
        await icse.edit(
            f"Invalid time type specified. Expected m , h , d or w not as {icst}"
        )
        return
    if user.id == self_user.id:
        await icse.edit("**⪼ لا استطيـع كتم نفسـي 𓆰،**")
        return
    try:
        await icse.client(
            EditBannedRequest(
                event.chat_id,
                user.id,
                ChatBannedRights(until_date=itime, send_messages=True),
            )
        )
        if reason:
            await icse.edit(
                f"{_format.mentionuser(user.first_name, user.id)} was muted in {event.chat.title}\n"
                f"**Muted for : **{icst}\n"
                f"**Reason : **__{reason}__"
            )
            if BOTLOG:
                await event.client.send_message(
                    BOTLOG_CHATID,
                    "#TMUTE\n"
                    f"**User : **[{user.first_name}](tg://user?id={user.id})\n"
                    f"**Chat : **{event.chat.title}(`{event.chat_id}`)\n"
                    f"**Muted for : **`{icst}`\n"
                    f"**Reason : **`{reason}`",
                )
        else:
            await icse.edit(
                f"{_format.mentionuser(user.first_name, user.id)} was muted in {event.chat.title}\n"
                f"Muted for {icst}\n"
            )
            if BOTLOG:
                await event.client.send_message(
                    BOTLOG_CHATID,
                    "#TMUTE\n"
                    f"**User : **[{user.first_name}](tg://user?id={user.id})\n"
                    f"**Chat : **{event.chat.title}(`{event.chat_id}`)\n"
                    f"**Muted for : **`{icst}`",
                )
    except UserIdInvalidError:
        return await icse.edit("`Uh oh my mute logic broke!`")
    except UserAdminInvalidError:
        return await icse.edit(
            "`Either you're not an admin or you tried to mute an admin that you didn't promote`"
        )
    except Exception as e:
        return await icse.edit(f"`{str(e)}`")


@zedub.zed_cmd(
    pattern=r"احظر(?: |$)(.*)",
    command=("احظر", plugin_category),
    info={
        "header": "لـ حظـر عضـو لمـدة محـددة",
        "الاستخـدام": "{tr}احظر <الوقت><s/m/h/d/w> [السبب] بالـرد ع العضـو",
    },
)
async def tban(event):
    if event.fwd_from:
        return
    if not await _check_admin(event):
        return
    icse = await edit_or_reply(event, "╮ ❐ جـاري الحـظࢪ ❏╰")
    user, reason = await get_user_from_event(event, icse)
    if not user:
        return
    if reason:
        reason = reason.split(" ", 1)
        tosh = len(reason)
        icst = reason[0]
        reason = reason[1] if tosh == 2 else None
    else:
        await icse.edit("you haven't mentioned time, check `.info tadmin`")
        return
    self_user = await event.client.get_me()
    itime = await extract_time(event, icst)
    if not itime:
        await icse.edit(
            f"Invalid time type specified. Expected m , h , d or w not as {icst}"
        )
        return
    if user.id == self_user.id:
        await icse.edit("**⪼ لا استطيـع حظر نفسـي 𓆰،**")
        return
    await icse.edit("`Whacking the pest!`")
    try:
        await event.client(
            EditBannedRequest(
                event.chat_id,
                user.id,
                ChatBannedRights(until_date=itime, view_messages=True),
            )
        )
    except UserAdminInvalidError:
        return await icse.edit(
            "`Either you're not an admin or you tried to ban an admin that you didn't promote`"
        )
    except BadRequestError:
        await icse.edit(NO_PERM)
        return
    try:
        reply = await event.get_reply_message()
        if reply:
            await reply.delete()
    except BadRequestError:
        await icse.edit("`I dont have message nuking rights! But still he was banned!`")
        return
    if reason:
        await icse.edit(
            f"{_format.mentionuser(user.first_name, user.id)} was banned in {event.chat.title}\n"
            f"banned for {icst}\n"
            f"Reason:`{reason}`"
        )
        if BOTLOG:
            await event.client.send_message(
                BOTLOG_CHATID,
                "#TBAN\n"
                f"**User : **[{user.first_name}](tg://user?id={user.id})\n"
                f"**Chat : **{event.chat.title}(`{event.chat_id}`)\n"
                f"**Banned untill : **`{icst}`\n"
                f"**Reason : **__{reason}__",
            )
    else:
        await icse.edit(
            f"{_format.mentionuser(user.first_name, user.id)} was banned in {event.chat.title}\n"
            f"banned for {icst}\n"
        )
        if BOTLOG:
            await event.client.send_message(
                BOTLOG_CHATID,
                "#TBAN\n"
                f"**User : **[{user.first_name}](tg://user?id={user.id})\n"
                f"**Chat : **{event.chat.title}(`{event.chat_id}`)\n"
                f"**Banned untill : **`{icst}`",
            )
