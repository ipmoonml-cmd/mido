import re

from telethon.tl.types import Channel, Chat, User
from telethon.tl import functions, types
from telethon.tl.functions.messages import CheckChatInviteRequest, DeleteChatUserRequest, GetFullChatRequest, ImportChatInviteRequest
from telethon.errors import (ChannelInvalidError, ChannelPrivateError, ChannelPublicGroupNaError, InviteHashEmptyError, InviteHashExpiredError, InviteHashInvalidError)
from telethon.tl.functions.channels import GetFullChannelRequest, GetParticipantsRequest, InviteToChannelRequest
from zira import *
from zira import zedub
from zira.utils import admin_cmd
from ..core.managers import edit_delete, edit_or_reply


async def get_chatinfo(event):
    chat = event.pattern_match.group(1)
    chat_info = None
    if chat:
        try:
            chat = int(chat)
        except ValueError:
            pass
    if not chat:
        if event.reply_to_msg_id:
            replied_msg = await event.get_reply_message()
            if replied_msg.fwd_from and replied_msg.fwd_from.channel_id is not None:
                chat = replied_msg.fwd_from.channel_id
        else:
            chat = event.chat_id
    try:
        chat_info = await event.client(GetFullChatRequest(chat))
    except Exception:
        try:
            chat_info = await event.client(GetFullChannelRequest(chat))
        except ChannelInvalidError:
            await event.reply("**⎉╎لم يتم العثور على المجموعة او القناة**")
            return None
        except ChannelPrivateError:
            await event.reply("**⎉╎لا يمكنني استخدام الامر من الكروبات او القنوات الخاصة**")
            return None
        except ChannelPublicGroupNaError:
            await event.reply("**⎉╎لم يتم العثور على المجموعة او القناة**")
            return None
        except (TypeError, ValueError) as err:
            await event.reply("**⎉╎رابط الكروب غير صحيح**")
            return None
    return chat_info


def make_mention(user):
    if user.username:
        return f"@{user.username}"
    else:
        return inline_mention(user)


def inline_mention(user):
    full_name = user_full_name(user) or "No Name"
    return f"[{full_name}](tg://user?id={user.id})"


def user_full_name(user):
    names = [user.first_name, user.last_name]
    names = [i for i in list(names) if i]
    full_name = ' '.join(names)
    return full_name


def _username_from_arg(arg):
    """استخراج المعرف من نص قد يكون معرفاً أو رابط t.me."""
    arg = arg.strip()
    arg = re.sub(r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/", "", arg)
    return arg.strip("/").lstrip("@")


@zedub.zed_cmd(pattern=r"انضم ([\s\S]*)")
async def lol(event):
    a = event.text
    bol = a[6:]
    sweetie = "- جـارِ الانضمـام الـى الرابـط انتظـر قليـلاً . . ."
    zzz = await event.reply(sweetie, parse_mode=None, link_preview=None)
    try:
        await zedub(functions.channels.JoinChannelRequest(bol))
        await zzz.edit("**- تم الانضمـام .. بنجـاح  ✓**")
    except Exception as e:
        await zzz.edit(str(e))


@zedub.zed_cmd(pattern=r"غادر(?:\s|$)([\s\S]*)")
async def leave_chat(event):
    arg = (event.pattern_match.group(1) or "").strip()
    if not arg:
        # بدون معامل: مغادرة المجموعة/القناة الحالية
        if event.is_private:
            return await edit_delete(
                event, "**- هذا الأمر يستخدم داخل المجموعات والقنوات فقط**"
            )
        zzz = await event.reply("- جـارِ المغـادرة . . .", parse_mode=None, link_preview=None)
        try:
            if event.is_channel:
                await event.client(
                    functions.channels.LeaveChannelRequest(event.chat_id)
                )
            else:
                # مجموعة عادية: المغادرة عبر حذف النفس من الأعضاء
                await event.client(
                    DeleteChatUserRequest(chat_id=event.chat_id, user_id="me")
                )
        except Exception as e:
            return await zzz.edit(f"**- تعذرت المغادرة**\n`{e}`")
        try:
            await zzz.edit("**- تم المغـادرة .. بنجـاح  ✓**")
        except Exception:
            # غادرنا المجموعة بالفعل فلم يعد بالإمكان تعديل الرسالة
            pass
        return
    # مع معامل: مغادرة قناة/مجموعة بالمعرف أو الرابط
    target = arg
    link_match = re.search(r"(?:t\.me|telegram\.me)/\+([A-Za-z0-9_-]+)", target)
    if link_match:
        return await edit_delete(
            event,
            "**- لا يمكن المغادرة عبر رابط دعوة خاص، استخدم معرف القناة/المجموعة أو اسمها**",
        )
    target = re.sub(
        r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/", "", target
    ).strip("/").lstrip("@")
    if target.lstrip("-").isdigit():
        target = int(target)
    sweetie = "- جـارِ المغـادرة مـن القنـاة . . ."
    zzz = await event.reply(sweetie, parse_mode=None, link_preview=None)
    try:
        await event.client(functions.channels.LeaveChannelRequest(target))
        await zzz.edit("**- تم المغـادرة .. بنجـاح  ✓**")
    except Exception as e:
        await zzz.edit(str(e))


@zedub.zed_cmd(pattern=r"اضافه ([\s\S]*)")
async def _(event):
    to_add_users = event.pattern_match.group(1)
    if not event.is_channel and event.is_group:
        for user_id in to_add_users.split(" "):
            try:
                await event.client(
                    functions.messages.AddChatUserRequest(
                        chat_id=event.chat_id, user_id=user_id, fwd_limit=1000000
                    )
                )
            except Exception as e:
                return await edit_delete(event, f"`{str(e)}`", 5)
    else:
        for user_id in to_add_users.split(" "):
            try:
                await event.client(
                    functions.channels.InviteToChannelRequest(
                        channel=event.chat_id, users=[user_id]
                    )
                )
            except Exception as e:
                return await edit_delete(event, f"`{e}`", 5)

    await edit_or_reply(event, f"**{to_add_users} تم اضافته بنجاح ✓**")


@zedub.zed_cmd(
    pattern=r"ضيف\s+((?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/\S+|\+[A-Za-z0-9_-]{10,})"
)
async def add_via_link(event):
    """الانضمام إلى مجموعة عبر رابطها: `.ضيف <رابط>`."""
    link = event.pattern_match.group(1).strip()
    zzz = await event.reply(
        "- جـارِ الانضمـام الـى الرابـط انتظـر قليـلاً . . .",
        parse_mode=None,
        link_preview=None,
    )
    try:
        invite = re.search(
            r"(?:t\.me|telegram\.me)/(?:\+|joinchat/)([A-Za-z0-9_-]+)", link
        )
        if invite:
            await event.client(ImportChatInviteRequest(invite.group(1)))
        elif link.startswith("+"):
            await event.client(ImportChatInviteRequest(link[1:]))
        else:
            username = _username_from_arg(link)
            if not username:
                return await zzz.edit("**- الرابط غير صحيح**")
            await event.client(functions.channels.JoinChannelRequest(username))
        await zzz.edit("**- تم الانضمـام .. بنجـاح  ✓**")
    except Exception as e:
        await zzz.edit(f"**- تعذر الانضمام عبر الرابط**\n`{e}`")


@zedub.zed_cmd(pattern=r"البوتات\s+([\s\S]+)")
async def add_bot(event):
    """إضافة بوت إلى المجموعة الحالية: `.البوتات <معرف/رابط البوت>`."""
    arg = (event.pattern_match.group(1) or "").strip()
    if not arg:
        return  # بلا وسيط — يخص أمر عرض البوتات
    if event.is_private:
        return await edit_delete(
            event, "**- هذا الأمر يستخدم داخل المجموعات فقط**"
        )
    username = _username_from_arg(arg.split()[0])
    try:
        entity = await event.client.get_entity(username)
    except Exception:
        return  # لا يمكن حله هنا — أمر عرض البوتات يبلّغ عن الخطأ
    if not isinstance(entity, User):
        return  # وسيط مجموعة/قناة — يخص أمر عرض البوتات
    if not entity.bot:
        return await edit_delete(
            event, "**- هذا المعرف ليس بوتاً، استخدم معرف بوت صحيح**"
        )
    try:
        if not event.is_channel and event.is_group:
            await event.client(
                functions.messages.AddChatUserRequest(
                    chat_id=event.chat_id, user_id=entity, fwd_limit=1000000
                )
            )
        else:
            await event.client(
                functions.channels.InviteToChannelRequest(
                    channel=event.chat_id, users=[entity]
                )
            )
    except Exception as e:
        return await edit_delete(event, f"`{e}`", 5)
    await edit_or_reply(event, f"**{make_mention(entity)} تم اضافته بنجاح ✓**")


@zedub.zed_cmd(pattern=r"ضيف(?:\s|$)([\s\S]*)")
async def add_user(event):
    """إضافة شخص إلى المجموعة الحالية بالرد أو بالمعرف: `.ضيف` / `.ضيف @username`."""
    arg = (event.pattern_match.group(1) or "").strip()
    # الروابط يملكها معالج `.ضيف + رابط` أعلاه
    if arg and (
        "t.me/" in arg
        or "telegram.me/" in arg
        or arg.startswith("+")
        or arg.startswith("http")
    ):
        return
    reply = await event.get_reply_message()
    if reply and reply.sender_id:
        target = reply.sender_id
        display = f"[{reply.sender_id}](tg://user?id={reply.sender_id})"
    elif arg:
        target = arg.split()[0].lstrip("@")
        display = target
    else:
        return await edit_delete(
            event,
            "**- الاستخدام:** `.ضيف` بالرد على رسالة الشخص، أو `.ضيف @username`",
        )
    if event.is_private:
        return await edit_delete(
            event, "**- هذا الأمر يستخدم داخل المجموعات فقط**"
        )
    try:
        if not event.is_channel and event.is_group:
            await event.client(
                functions.messages.AddChatUserRequest(
                    chat_id=event.chat_id, user_id=target, fwd_limit=1000000
                )
            )
        else:
            await event.client(
                functions.channels.InviteToChannelRequest(
                    channel=event.chat_id, users=[target]
                )
            )
    except Exception as e:
        return await edit_delete(event, f"`{e}`", 5)
    await edit_or_reply(event, f"**{display} تم اضافته بنجاح ✓**")
