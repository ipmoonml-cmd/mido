# Mido ®
# Ported from ZED (Admin/الادمن.py).
# Commands: .رفع مشرف, .تك, .دي, .رفع القيود, .تقيد, .الغاء تقيد, .طرد

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "الادمن"

from . import BOTLOG, BOTLOG_CHATID
from . import get_user_from_event
from ..sql_helper.mute_sql import is_muted, mute, unmute

#     Z - Userbot
#     edit - @ZedThon

# ====================================================== #

from asyncio import sleep

from telethon import functions
from telethon.errors import (
    BadRequestError,
    ImageProcessFailedError,
    PhotoCropSizeSmallError,
)
from telethon.errors.rpcerrorlist import (
    UserAdminInvalidError, 
    UserIdInvalidError, 
)
from telethon.tl.functions.channels import (
    EditAdminRequest,
    EditBannedRequest,
    EditPhotoRequest,
)
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import (
    ChatAdminRights, 
    ChatBannedRights, 
    MessageMediaPhoto, 
)

# ====================================================== #
#                     OWNER - ZlZZl77
# ====================================================== #

PP_TOO_SMOL = "⪼ **الصورة صغيرة جدًا** 𓆰."
PP_ERROR = "⪼ **فشل أثناء معالجة الصورة** 𓆰."
NO_ADMIN = "⪼ **أنا لست مشرف هنا!!** 𓆰."
NO_PERM = "⪼ **ليس لدي أذونات كافية!** 𓆰."
CHAT_PP_CHANGED = "⪼ **تغيرت صورة الدردشة** 𓆰."
INVALID_MEDIA = "⪼ **ملحق غير صالح** 𓆰."

BANNED_RIGHTS = ChatBannedRights(
    until_date=None,
    view_messages=True,
    send_messages=True,
    send_media=True,
    send_stickers=True,
    send_gifs=True,
    send_games=True,
    send_inline=True,
    embed_links=True,
)

UNBAN_RIGHTS = ChatBannedRights(
    until_date=None,
    send_messages=None,
    send_media=None,
    send_stickers=None,
    send_gifs=None,
    send_games=None,
    send_inline=None,
    embed_links=None,
)

MUTE_RIGHTS = ChatBannedRights(until_date=None, send_messages=True)
UNMUTE_RIGHTS = ChatBannedRights(until_date=None, send_messages=False)

# ====================================================== #

@zedub.zed_cmd(
    pattern=r"رفع مشرف(?: |$)(.*)",
    command=("رفع مشرف", plugin_category),
    info={"header": "لـ رفع مشرف", "الاستخـدام": "{tr}رفع مشرف"},
)
async def promote(promt):
    if promt.fwd_from:
        return
    chat = await promt.get_chat()
    admin = chat.admin_rights
    creator = chat.creator
    if not admin and not creator:
        await edit_or_reply(promt, NO_ADMIN)
        return
    new_rights = ChatAdminRights(
        add_admins=False,
        invite_users=True,
        change_info=False,
        ban_users=False,
        delete_messages=True,
        pin_messages=True,
    )
    icse = await edit_or_reply(promt, "**╮ ❐  جـاري ࢪفعه مشرف  ❏╰**")
    user, rank = await get_user_from_event(promt)
    if not rank:
        rank = "مشرف"
    if not user:
        return
    try:
        await promt.client(EditAdminRequest(promt.chat_id, user.id, new_rights, rank))
        await icse.edit("**- ❝ ⌊  تم تـرقيتـه مشـرف 𓆰.**")
    except BadRequestError:
        await icse.edit(NO_PERM)
        return
    if BOTLOG:
        await promt.client.send_message(
            BOTLOG_CHATID,
            "#مشرف\n"
            f"المستخدم: [{user.first_name}](tg://user?id={user.id})\n"
            f"الدردشه: {promt.chat.title}(`{promt.chat_id}`)",
        )

# ====================================================== #

@zedub.zed_cmd(
    pattern=r"تك(?: |$)(.*)",
    command=("تك", plugin_category),
    info={"header": "لـ تك", "الاستخـدام": "{tr}تك"},
)
async def demote(dmod):
    if dmod.fwd_from:
        return
    chat = await dmod.get_chat()
    admin = chat.admin_rights
    creator = chat.creator
    if not admin and not creator:
        await edit_or_reply(dmod, NO_ADMIN)
        return
    icse = await edit_or_reply(dmod, "↮")
    rank = "مشرف"
    user = await get_user_from_event(dmod)
    user = user[0]
    if not user:
        return
    newrights = ChatAdminRights(
        add_admins=None,
        invite_users=None,
        change_info=None,
        ban_users=None,
        delete_messages=None,
        pin_messages=None,
    )
    try:
        await dmod.client(EditAdminRequest(dmod.chat_id, user.id, newrights, rank))
    except BadRequestError:
        await icse.edit(NO_PERM)
        return
    await icse.edit("**- ❝ ⌊  تم تنزلـيه من الاشـرف بنجـاح  𓆰.**")
    if BOTLOG:
        await dmod.client.send_message(
            BOTLOG_CHATID,
            "#تنزيل_مشرف\n"
            f"المستخدم: [{user.first_name}](tg://user?id={user.id})\n"
            f"الدردشه: {dmod.chat.title}(`{dmod.chat_id}`)",
        )

# ====================================================== #

@zedub.zed_cmd(
    pattern=r"دي(?: |$)(.*)",
    command=("دي", plugin_category),
    info={"header": "لـ دي", "الاستخـدام": "{tr}دي"},
)
async def ban(bon):
    if bon.fwd_from:
        return
    chat = await bon.get_chat()
    admin = chat.admin_rights
    creator = chat.creator
    if not admin and not creator:
        await edit_or_reply(bon, NO_ADMIN)
        return
    user, reason = await get_user_from_event(bon)
    if not user:
        return
    icse = await edit_or_reply(bon, "**╮ ❐  جـاري حظره  ❏╰**")
    try:
        await bon.client(EditBannedRequest(bon.chat_id, user.id, BANNED_RIGHTS))
    except BadRequestError:
        await icse.edit(NO_PERM)
        return
    try:
        reply = await bon.get_reply_message()
        if reply:
            await reply.delete()
    except BadRequestError:
        await icse.edit(
            "** ⪼ ليس لدي صلاحيـة حذف الرسـائل لڪنه لايـزال محظـور 𓆰،**"
        )
        return
    if reason:
        await icse.edit(f"`{str(user.id)}` محظور !!\n دقيقه: {reason}")
    else:
        await icse.edit(f"`{str(user.id)}` محظور !!")
    if BOTLOG:
        await bon.client.send_message(
            BOTLOG_CHATID,
            "#حظر\n"
            f"المستخدم: [{user.first_name}](tg://user?id={user.id})\n"
            f"الدردشه: {bon.chat.title}(`{bon.chat_id}`)",
        )

# ====================================================== #

@zedub.zed_cmd(
    pattern=r"رفع القيود(?: |$)(.*)",
    command=("رفع القيود", plugin_category),
    info={"header": "لـ رفع القيود", "الاستخـدام": "{tr}رفع القيود"},
)
async def nothanos(unbon):
    if unbon.fwd_from:
        return
    chat = await unbon.get_chat()
    admin = chat.admin_rights
    creator = chat.creator
    if not admin and not creator:
        await edit_or_reply(unbon, NO_ADMIN)
        return
    icse = await edit_or_reply(unbon, "**╮ ❐  جـاري رفـع القيـود  ❏╰**")
    user = await get_user_from_event(unbon)
    user = user[0]
    if not user:
        return
    try:
        await unbon.client(EditBannedRequest(unbon.chat_id, user.id, UNBAN_RIGHTS))
        await icse.edit("تم رفع جميع القيود")
        if BOTLOG:
            await unbon.client.send_message(
                BOTLOG_CHATID,
                "#رفع_القيود\n"
                f"المستخدم: [{user.first_name}](tg://user?id={user.id})\n"
                f"الدردشه: {unbon.chat.title}(`{unbon.chat_id}`)",
            )
    except UserIdInvalidError:
        await icse.edit("**- ❝ ⌊  تم رفـع جميـع القيـود بنجـاح  𓆰.**")

# ====================================================== #

@zedub.zed_cmd(
    pattern=r"تقيد(?: |$)(.*)",
    command=("تقيد", plugin_category),
    info={"header": "لـ تقيد", "الاستخـدام": "{tr}تقيد"},
)
async def startmute(event):
    if event.fwd_from:
        return
    if event.is_private:
        await event.edit("**╮ ❐  جـاري تقيده  ❏╰**")
        await sleep(3)
        await event.get_reply_message()
        userid = event.chat_id
        replied_user = await event.client(GetFullUserRequest(userid))
        chat_id = event.chat_id
        if is_muted(userid, chat_id):
            return await event.edit("**╮ ❐ المسـتخدم مقيد بالفعـل  ❏╰**")
        try:
            mute(userid, chat_id)
        except Exception as e:
            await event.edit("حدث خطأ!\nالخطأ هو " + str(e))
        else:
            await event.edit("**╮ ❐ تم تقـيده  ❏╰**")
        if BOTLOG:
            await event.client.send_message(
                BOTLOG_CHATID,
                "#تقيد\n"
                f"المستخدم: [{replied_user.user.first_name}](tg://user?id={userid})\n"
                f"الدردشه: {event.chat.title}(`{event.chat_id}`)",
            )
    else:
        chat = await event.get_chat()
        user, reason = await get_user_from_event(event)
        if not user:
            return
        if user.id == zedub.uid:
            return await edit_or_reply(event, "**- ❝ ⌊  لا استـطيع تقيـد نفـسي  𓆰.**")
        if is_muted(user.id, event.chat_id):
            return await edit_or_reply(event, "**╮ ❐ المسـتخدم مقيد بالفعـل  ❏╰**")
        try:
            admin = chat.admin_rights
            creator = chat.creator
            if not admin and not creator:
                await edit_or_reply(
                    event, "** ⪼ لا استطيع تقـيد شخص بـدون صلاحـيات الشرفـين 𓆰،** "
                )
                return
            result = await event.client(
                functions.channels.GetParticipantRequest(
                    channel=event.chat_id, user_id=user.id
                )
            )
            try:
                if result.participant.banned_rights.send_messages:
                    return await edit_or_reply(
                        event,
                        "**مقيد بالفعل- **",
                    )
            except:
                pass
            await event.client(EditBannedRequest(event.chat_id, user.id, MUTE_RIGHTS))
        except UserAdminInvalidError:
            if "admin_rights" in vars(chat) and vars(chat)["admin_rights"] is not None:
                if chat.admin_rights.delete_messages is not True:
                    return await edit_or_reply(
                        event,
                        "**⪼ لا يمكنك كتم أي شخص إذا لم يكن لديك إذن حذف الرسائل  𓆰،**",
                    )
            elif "creator" not in vars(chat):
                return await edit_or_reply(
                    event, "**⪼ لا يمكنك كتم أي شخص بدون صلاحيه مشرفين  𓆰، ** "
                )
            try:
                mute(user.id, event.chat_id)
            except Exception as e:
                return await edit_or_reply(event, "حدث خطأ!\nالخطأ هو " + str(e))
        except Exception as e:
            return await edit_or_reply(event, f"**خطأ : **`{str(e)}`")
        if reason:
            await edit_or_reply(
                event,
                f" المستخدم ↫[{user.first_name}](tg://user?id={user.id})تم تقيده بنجاح✅"
                #                 f"`Reason:`{reason}",
            )
        else:
            await edit_or_reply(
                event,
                f"المستخدم ↫[{user.first_name}](tg://user?id={user.id})تم تقيده بنجاح✅",
            )
        if BOTLOG:
            await event.client.send_message(
                BOTLOG_CHATID,
                "#تقيد\n"
                f"المستخدم: [{user.first_name}](tg://user?id={user.id})\n"
                f"الدردشه: {event.chat.title}(`{event.chat_id}`)",
            )

# ====================================================== #

@zedub.zed_cmd(
    pattern=r"الغاء تقيد(?: |$)(.*)",
    command=("الغاء تقيد", plugin_category),
    info={"header": "لـ الغاء تقيد", "الاستخـدام": "{tr}الغاء تقيد"},
)
async def endmute(event):
    if event.fwd_from:
        return
    if event.is_private:
        await event.edit("**╮ ❐  جـاري الغـاء تقيده  ❏╰**")
        await sleep(3)
        userid = event.chat_id
        replied_user = await event.client(GetFullUserRequest(userid))
        chat_id = event.chat_id
        if not is_muted(userid, chat_id):
            return await event.edit("**❐ ⋮ هذا المستخدم غير مقيد هنا**")
        try:
            unmute(userid, chat_id)
        except Exception as e:
            await event.edit("حدث خطأ!\nالخطأ هو " + str(e))
        else:
            await event.edit("** - ❝ ⌊  تم رفـع القيـود عـنه  𓆰.**")
        if BOTLOG:
            await event.client.send_message(
                BOTLOG_CHATID,
                "#رفع_القيود\n"
                f"المستخدم: [{replied_user.user.first_name}](tg://user?id={userid})\n"
                f"الدردشه: {event.chat.title}(`{event.chat_id}`)",
            )
    else:
        user = await get_user_from_event(event)
        user = user[0]
        if not user:
            return
        try:
            if is_muted(user.id, event.chat_id):
                unmute(user.id, event.chat_id)
            else:
                result = await event.client(
                    functions.channels.GetParticipantRequest(
                        channel=event.chat_id, user_id=user.id
                    )
                )
                try:
                    if result.participant.banned_rights.send_messages:
                        await event.client(
                            EditBannedRequest(event.chat_id, user.id, UNBAN_RIGHTS)
                        )
                except:
                    return await edit_or_reply(
                        event,
                        "هذا المستخدم غير مقيد هنا~~",
                    )
        except Exception as e:
            return await edit_or_reply(event, f"**خطأ : **`{str(e)}`")
        await edit_or_reply(event, "** - ❝ ⌊  تم رفـع القيـود عـنه  𓆰.**")
        if BOTLOG:
            await event.client.send_message(
                BOTLOG_CHATID,
                "#رفع_القيود\n"
                f"المستخدم: [{user.first_name}](tg://user?id={user.id})\n"
                f"الدردشه: {event.chat.title}(`{event.chat_id}`)",
            )

# ====================================================== #

@zedub.zed_cmd(
    pattern=r"طرد(?: |$)(.*)",
    command=("طرد", plugin_category),
    info={"header": "لـ طرد", "الاستخـدام": "{tr}طرد"},
)
async def kick(usr):
    if usr.fwd_from:
        return
    chat = await usr.get_chat()
    admin = chat.admin_rights
    creator = chat.creator
    if not admin and not creator:
        await edit_or_reply(usr, NO_ADMIN)
        return
    user, reason = await get_user_from_event(usr)
    if not user:
        await edit_or_reply(usr, "**تعذر جلب المستخدم.**")
        return
    icse = await edit_or_reply(usr, "**جـاري طرد...**")
    try:
        await usr.client.kick_participant(usr.chat_id, user.id)
        await sleep(0.5)
    except Exception as e:
        await icse.edit(NO_PERM + f"\n{str(e)}")
        return
    if reason:
        await icse.edit(
            f"**- ❝ ⌊  تم طرد** [{user.first_name}](tg://user?id={user.id})  𓆰."
        )
    else:
        await icse.edit(
            f"**- ❝ ⌊  تم طرد** [{user.first_name}](tg://user?id={user.id})  𓆰."
        )
    if BOTLOG:
        await usr.client.send_message(
            BOTLOG_CHATID,
            "#طرد\n"
            f"المستخدم: [{user.first_name}](tg://user?id={user.id})\n"
            f"الدردشه: {usr.chat.title}(`{usr.chat_id}`)\n",
        )

# ====================================================== #

