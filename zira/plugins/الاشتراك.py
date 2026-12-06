# Mido
# Copyright (C) 2022 Mido . All Rights Reserved
#
# This file is a part of < https://github.com/Mido/Mido/ >
# PLease read the GNU Affero General Public License in
# <https://www.github.com/Mido/Mido/blob/master/LICENSE/>.

"""اوامـر الاشتـراك الاجبـاري (الفئـة .م14)

القنوات تؤخذ فقط من فارات المستخدم نفسه :
    Custom_Pm_Channel  -> قناة اشتراك الخاص
    Custom_G_Channel   -> قناة اشتراك الكروب
ولا يتم تثبيت اي قناة داخل الكود ولا الانضمام لاي قناة تلقائياً.

حالة التفعيل محفوظة في الفارات (gvar) وليست في الذاكرة فقط :
    forcesub_pm            = "true"  -> الاشتراك الاجباري للخاص مفعّل
    forcesub_<chat_id>     = "true"  -> الاشتراك الاجباري مفعّل في هذا الكروب
مفتاحا forcesub_<chat_id> و Custom_G_Channel يقرأهما عرض اعدادات الكروب
في مسار عمل آخر - لا تغيّر اسماء هذه المفاتيح.
"""

import re
import time

from telethon.errors import UserNotParticipantError
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.types import (
    ChannelParticipantAdmin,
    ChannelParticipantCreator,
    ChatParticipantAdmin,
    ChatParticipantCreator,
    User,
)
from telethon.utils import get_display_name

from . import zedub

from ..Config import Config
from ..core.logger import logging
from ..core.managers import edit_or_reply
from ..sql_helper.globals import addgvar, delgvar, gvarstatus

plugin_category = "الاشتراك الاجباري"
LOGS = logging.getLogger(__name__)

PM_CHANNEL_VAR = "Custom_Pm_Channel"
GROUP_CHANNEL_VAR = "Custom_G_Channel"
PM_STATE_VAR = "forcesub_pm"

# فحص العضوية مكلف (طلب API لكل رسالة) لذلك نستخدم ذاكرة قصيرة فقط،
# والفارات هي مصدر الحقيقة دائماً لحالة التفعيل والقنوات.
_MEMBER_CACHE = {}
_MEMBER_CACHE_TTL = 300  # 5 دقائق
_PROMPT_THROTTLE = {}
_PROMPT_THROTTLE_SECONDS = 60  # تنبيه واحد لكل شخص كل دقيقة كحد اقصى


def group_state_var(chat_id):
    """مفتاح حالة الاشتراك الاجباري الخاص بكروب معيّن."""
    return f"forcesub_{chat_id}"


def _normalize_channel(raw):
    """تحويل مدخل المستخدم الى يوزر قناة نظيف او None اذا كان غير صالح.

    يقبل : @username ، username ، t.me/username ، https://t.me/username
    """
    if not raw:
        return None
    text = raw.strip().strip("@").strip()
    if not text:
        return None
    text = re.sub(r"^https?://", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^t\.me/", "", text, flags=re.IGNORECASE)
    text = text.strip("/").split("/")[0].split("?")[0].split("#")[0].strip()
    if not re.fullmatch(r"[A-Za-z0-9_]{5,32}", text):
        return None
    return text


async def _channel_from_arg_or_chat(event, arg):
    """قناة من نص الامر، او من الشات الحالي اذا كان الامر مرسلاً داخل قناة."""
    username = _normalize_channel(arg)
    if username:
        return username
    if event.is_channel and not event.is_group:
        try:
            chat = await event.get_chat()
        except Exception:
            return None
        username = getattr(chat, "username", None)
        if username:
            return _normalize_channel(username)
    return None


def _is_exempt(sender_id):
    """صاحب الحساب والمالك والمطورون - لا يخضعون للاشتراك الاجباري."""
    try:
        if sender_id == zedub.uid:
            return True
    except Exception:
        pass
    try:
        if sender_id == Config.OWNER_ID:
            return True
    except Exception:
        pass
    try:
        if sender_id in (Config.SUDO_USERS or set()):
            return True
    except Exception:
        pass
    return False


async def _is_group_admin(client, chat_id, user_id):
    """هل المرسل مشرف/منشئ في الكروب - اي خطأ يعني اعتباره غير مشرف."""
    try:
        perms = await client.get_permissions(chat_id, user_id)
        participant = perms.participant
    except Exception:
        return False
    return isinstance(
        participant,
        (
            ChannelParticipantCreator,
            ChannelParticipantAdmin,
            ChatParticipantCreator,
            ChatParticipantAdmin,
        ),
    )


async def _is_channel_member(client, channel, user_id):
    """True اذا كان مشتركاً، False اذا لم يكن مشتركاً، None اذا تعذّر الفحص.

    تعذّر الفحص (قناة محذوفة/خاصة لا نستطيع الوصول لها/خطأ شبكة)
    يعني ترك الرسالة تمر ولا ايقاف البوت - الفحص لا يكسر المحادثة ابداً.
    """
    cache_key = (channel, user_id)
    now = time.monotonic()
    cached = _MEMBER_CACHE.get(cache_key)
    if cached is not None and now - cached[1] < _MEMBER_CACHE_TTL:
        return cached[0]
    try:
        await client(GetParticipantRequest(channel, user_id))
    except UserNotParticipantError:
        _MEMBER_CACHE[cache_key] = (False, now)
        return False
    except Exception as exc:
        LOGS.info(
            f"forcesub: membership check failed for {user_id} in @{channel}: {exc}"
        )
        return None
    _MEMBER_CACHE[cache_key] = (True, now)
    return True


def _prompt_throttled(key):
    """True اذا تم ارسال تنبيه لهذا المفتاح مؤخراً (لمنع اغراق الشات)."""
    now = time.monotonic()
    last = _PROMPT_THROTTLE.get(key, 0)
    if now - last < _PROMPT_THROTTLE_SECONDS:
        return True
    _PROMPT_THROTTLE[key] = now
    return False


# =========================================================== #
#                       اوامـر الاضـافـة                      #
# =========================================================== #


@zedub.zed_cmd(
    pattern=r"(?:ضع|وضع) اشتراك الخاص(?:\s|$)([\s\S]*)",
    command=("ضع اشتراك الخاص", plugin_category),
)
async def set_pm_channel(event):
    """اضافة قناة اشتراك الخاص للفارات"""
    arg = event.pattern_match.group(1)
    channel = await _channel_from_arg_or_chat(event, arg)
    if not channel:
        return await edit_or_reply(
            event,
            "**⎉╎الاستخـدام :** `.ضع اشتراك الخاص` + معرف القناة\n"
            "**⎉╎مثـال :** `.ضع اشتراك الخاص @username`\n"
            "**⎉╎او ارسـل الامـر فقـط داخـل القنـاة ✓**",
        )
    delgvar(PM_CHANNEL_VAR)
    addgvar(PM_CHANNEL_VAR, channel)
    state = (
        "**⎉╎الاشتـراك الاجبـاري للخـاص مفعّـل الان ✓**"
        if gvarstatus(PM_STATE_VAR) == "true"
        else "**⎉╎لـ تفعيـل الاشتـراك الاجبـاري للخـاص ارسـل :** `.تفعيل اشتراك الخاص`"
    )
    await edit_or_reply(
        event,
        "**⎉╎تم اضافـة قنـاة اشتـراك الخـاص بنجـاح ☑️**\n"
        f"**⎉╎القنـاة :** @{channel}\n"
        f"**⎉╎الرابـط :** https://t.me/{channel}\n\n{state}",
    )


@zedub.zed_cmd(
    pattern=r"(?:ضع|وضع) اشتراك الكروب(?:\s|$)([\s\S]*)",
    command=("ضع اشتراك الكروب", plugin_category),
    groups_only=True,
)
async def set_group_channel(event):
    """اضافة قناة اشتراك الكروب للفارات + تفعيل الاشتراك تلقائياً"""
    arg = event.pattern_match.group(1)
    channel = _normalize_channel(arg)
    if not channel:
        return await edit_or_reply(
            event,
            "**⎉╎الاستخـدام :** `.ضع اشتراك الكروب` + معرف القناة\n"
            "**⎉╎مثـال :** `.ضع اشتراك الكروب @username`\n"
            "**⎉╎ارسـل الامـر داخـل الكـروب ✓**",
        )
    delgvar(GROUP_CHANNEL_VAR)
    addgvar(GROUP_CHANNEL_VAR, channel)
    # حسب قائمة .م14 : تفعيل اشتراك الكروب تلقائي بمجرد اضافة القناة
    addgvar(group_state_var(event.chat_id), "true")
    await edit_or_reply(
        event,
        "**⎉╎تم اضافـة قنـاة اشتـراك الكـروب بنجـاح ☑️**\n"
        f"**⎉╎القنـاة :** @{channel}\n"
        f"**⎉╎الرابـط :** https://t.me/{channel}\n\n"
        "**⎉╎الاشتـراك الاجبـاري للكـروب مفعّـل الان تلقائيـاً ✓**\n"
        "**⎉╎لـ تعطيلـه ارسـل :** `.تعطيل اشتراك الكروب`",
    )


# =========================================================== #
#                     اوامـر التفعيـل/التعطيـل                #
# =========================================================== #


@zedub.zed_cmd(
    pattern=r"تفعيل اشتراك الخاص(?:\s|$)(.*)",
    command=("تفعيل اشتراك الخاص", plugin_category),
)
async def enable_pm_forcesub(event):
    """تفعيل الاشتراك الاجباري للخاص"""
    channel = gvarstatus(PM_CHANNEL_VAR)
    if not channel:
        return await edit_or_reply(
            event,
            "**⎉╎لا توجـد قنـاة اشتـراك للخـاص بعـد ❌**\n"
            "**⎉╎اضـف القنـاة اولاً :** `.ضع اشتراك الخاص @username`",
        )
    if gvarstatus(PM_STATE_VAR) == "true":
        return await edit_or_reply(
            event,
            "**⎉╎الاشتـراك الاجبـاري للخـاص مفعّـل بالفعـل ✓**\n"
            f"**⎉╎القنـاة :** @{channel}",
        )
    addgvar(PM_STATE_VAR, "true")
    await edit_or_reply(
        event,
        "**⎉╎تم تفعيـل الاشتـراك الاجبـاري للخـاص بنجـاح ☑️**\n"
        f"**⎉╎القنـاة :** @{channel}\n"
        "**⎉╎الان لا يستطيـع احـد مراسلتـك بالخـاص الا بعـد الاشتـراك بالقنـاة ✓**",
    )


@zedub.zed_cmd(
    pattern=r"تعطيل اشتراك الخاص(?:\s|$)(.*)",
    command=("تعطيل اشتراك الخاص", plugin_category),
)
async def disable_pm_forcesub(event):
    """تعطيل الاشتراك الاجباري للخاص"""
    if gvarstatus(PM_STATE_VAR) is None:
        return await edit_or_reply(
            event,
            "**⎉╎الاشتـراك الاجبـاري للخـاص غيـر مفعّـل اصلاً ❌**",
        )
    delgvar(PM_STATE_VAR)
    await edit_or_reply(
        event,
        "**⎉╎تم تعطيـل الاشتـراك الاجبـاري للخـاص بنجـاح ☑️**\n"
        "**⎉╎القنـاة المحفوظـة لـم تُحـذف ويمكنـك اعـادة التفعيـل بأمـر :** `.تفعيل اشتراك الخاص`",
    )


@zedub.zed_cmd(
    pattern=r"تعطيل اشتراك الكروب(?:\s|$)(.*)",
    command=("تعطيل اشتراك الكروب", plugin_category),
    groups_only=True,
)
async def disable_group_forcesub(event):
    """تعطيل الاشتراك الاجباري للكروب"""
    key = group_state_var(event.chat_id)
    if gvarstatus(key) is None:
        return await edit_or_reply(
            event,
            "**⎉╎الاشتـراك الاجبـاري للكـروب غيـر مفعّـل فـي هـذه المجموعـة ❌**",
        )
    delgvar(key)
    await edit_or_reply(
        event,
        "**⎉╎تم تعطيـل الاشتـراك الاجبـاري للكـروب بنجـاح ☑️**\n"
        "**⎉╎القنـاة المحفوظـة لـم تُحـذف ويمكنـك اعـادة التفعيـل بإعـادة اضافتهـا :** `.ضع اشتراك الكروب @username`",
    )


# =========================================================== #
#                        التنفيـذ (المراقـب)                   #
# =========================================================== #


@zedub.zed_cmd(incoming=True, edited=False)
async def forcesub_watcher(event):
    """مراقب الاشتراك الاجباري - يفحص كل رسالة واردة (كروب/خاص).

    اي خطأ اثناء الفحص يعني ترك الرسالة تمر - المراقب لا يكسر المحادثة ابداً.
    """
    try:
        if event.out:
            return
        if not event.is_group and not event.is_private:
            return
        sender_id = event.sender_id
        if not sender_id:
            return
        if _is_exempt(sender_id):
            return
        try:
            sender = await event.get_sender()
        except Exception:
            return
        if sender is None or not isinstance(sender, User):
            return
        if getattr(sender, "bot", False):
            return
        if event.is_private:
            await _enforce_pm(event, sender_id)
        else:
            await _enforce_group(event, sender_id, sender)
    except Exception as exc:
        LOGS.info(f"forcesub: watcher error: {exc}")


async def _enforce_group(event, sender_id, sender):
    chat_id = event.chat_id
    if gvarstatus(group_state_var(chat_id)) != "true":
        return
    channel = gvarstatus(GROUP_CHANNEL_VAR)
    if not channel:
        return
    if await _is_group_admin(event.client, chat_id, sender_id):
        return
    member = await _is_channel_member(event.client, channel, sender_id)
    if member is not False:
        return
    # غير مشترك : حذف الرسالة + تنبيه بالاشتراك
    try:
        await event.delete()
    except Exception as exc:
        LOGS.info(f"forcesub: could not delete message in {chat_id}: {exc}")
    if _prompt_throttled((chat_id, sender_id)):
        return
    name = get_display_name(sender) or "عزيزي"
    text = (
        "ᯓ Mido 𝗨𝘀𝗲𝗿𝗯𝗼𝘁 - الاشتـراك الاجبـاري 🛗 .\n\n"
        f"**⎉╎عـذراً [{name}](tg://user?id={sender_id}) .. لا يمكنك الكتابة في المجموعة قبل الاشتراك بالقناة 👇**\n"
        f"**⎉╎القنـاة :** @{channel}\n"
        f"**⎉╎الرابـط :** https://t.me/{channel}\n\n"
        "**⎉╎اشتـرك بالقنـاة ثـم أعـد إرسـال رسالتـك ✓**"
    )
    try:
        await event.client.send_message(chat_id, text, link_preview=False)
    except Exception as exc:
        LOGS.info(f"forcesub: could not send join prompt in {chat_id}: {exc}")


async def _enforce_pm(event, sender_id):
    if gvarstatus(PM_STATE_VAR) != "true":
        return
    channel = gvarstatus(PM_CHANNEL_VAR)
    if not channel:
        return
    member = await _is_channel_member(event.client, channel, sender_id)
    if member is not False:
        return
    # غير مشترك : تنبيه فقط - رسائل الخاص لا تُحذف
    if _prompt_throttled(("pm", sender_id)):
        return
    text = (
        "ᯓ Mido 𝗨𝘀𝗲𝗿𝗯𝗼𝘁 - الاشتـراك الاجبـاري 🛗 .\n\n"
        "**⎉╎عـذراً .. لا يمكنك مراسلتي بالخـاص قبل الاشتراك بالقناة 👇**\n"
        f"**⎉╎القنـاة :** @{channel}\n"
        f"**⎉╎الرابـط :** https://t.me/{channel}\n\n"
        "**⎉╎اشتـرك بالقنـاة ثـم أعـد إرسـال رسالتـك ✓**"
    )
    try:
        await event.reply(text, link_preview=False)
    except Exception as exc:
        LOGS.info(f"forcesub: could not send PM join prompt to {sender_id}: {exc}")
