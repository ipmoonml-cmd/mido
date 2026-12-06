# Mido ®
# محرك اقفال المجموعات — Lock Engine (اوامر المجموعه¹)
#
# الاوامر:
#   .قفل <النوع> / .فتح <النوع> — قفل / فتح نوع واحد في هذه المجموعة
#   .قفل الكل / .فتح الكل     — قفل / فتح كل الانواع
#   .قيد                      — (بدون وسيط) عرض الاستخدام + الاقفال المفعّلة
#                               (مع وسيط: تقييد محتوى الدردشة — الهاندلر في المجموعه.py)
#   .البوتات [معرف/رابط]     — عرض بوتات المجموعة
#   .الاعدادات                — عرض اعدادات المجموعة (الاقفال + الاشتراك الاجباري)
#
# التخزين: قائمة JSON واحدة لكل مجموعة في gvar بالاسم locks_<chat_id>
# (عناصرها كلمات القفل العربية كما في القائمة .م4 تماماً).
#
# ملاحظات على حدود التنفيذ (مُوثقة ايضاً في تقرير المهمة):
# - الحذف / الطرد / تنزيل المشرف تتم من حساب اليوزربوت نفسه، لذلك تعمل
#   فقط اذا كان الحساب مشرفاً في المجموعة ويملك الصلاحيات المطلوبة
#   (حذف الرسائل / حظر الاعضاء / رفع وتنزيل المشرفين). بدونها تفشل
#   المحاولة بهدوء ويُكتفى بحذف رسالة الخدمة + تحذير ان امكن.
# - قفل التفليش: حارس ضد المشرف الخائن — عند طرد عضو بواسطة مشرف
#   (ليس المالك) يتم تحذير المجموعة + تنزيل المشرف الطارد + محاولة
#   اعادة العضو المطرود. لا يمكن منع الطرد نفسه قبل وقوعه عبر API تيليجرام.
# - قفل الفشار: حسب وصف القائمة «مسح رسائل الفشار والسب والتكفير» —
#   يمسح الرسائل التي تحتوي 🍿 او كلمة «فشار» او اي لفظ من قائمة
#   السب والتكفير المدمجة ادناه (تُطابق بعد حذف التشكيل والتطويل).
# - قفل المميز: حسب وصف القائمة «ايموجي مشتركين تيليجرام بريميوم» —
#   يمسح الرسائل التي تحتوي ايموجي مخصص (MessageEntityCustomEmoji).
# - قفل تعديل الميديا: يُنفذ على حدث MessageEdited فقط (افضل جهد ممكن؛
#   تيليجرام لا يرسل كل التعديلات لعميل اليوزر في كل الحالات).
import asyncio
import json
import re

from telethon import events
from telethon.tl.functions.channels import EditAdminRequest, InviteToChannelRequest
from telethon.tl.functions.messages import AddChatUserRequest
from telethon.tl.types import (
    ChannelParticipantAdmin,
    ChannelParticipantCreator,
    ChannelParticipantsBots,
    ChatAdminRights,
    ChatParticipantAdmin,
    ChatParticipantCreator,
    MessageEntityCustomEmoji,
    MessageEntityMention,
    MessageEntityTextUrl,
    MessageEntityUrl,
    User,
)

from . import zedub

from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply
from ..sql_helper.globals import addgvar, delgvar, gvarstatus

LOGS = logging.getLogger(__name__)
plugin_category = "الادمن"

# انواع القفل — نفس كلمات القائمة .م4 تماماً (18 نوعاً)
LOCK_TYPES = [
    "البوتات",
    "الدردشه",
    "الصور",
    "المتحركه",
    "الملصقات",
    "الاضافه",
    "الدخول",
    "الميديا",
    "تعديل الميديا",
    "الفشار",
    "الفارسيه",
    "الروابط",
    "المعرفات",
    "التوجيه",
    "الانلاين",
    "المميز",
    "التفليش",
    "الكل",
]
LOCK_TYPES_SET = set(LOCK_TYPES)

# حروف فارسية خاصة (لا توجد في العربية) — لقفل الفارسيه
_PERSIAN_RE = re.compile("[گچپژ]")
# روابط — لقفل الروابط
_URL_RE = re.compile(r"(?:https?://|www\.|t\.me/|telegram\.me/)", re.IGNORECASE)
# معرفات @username — لقفل المعرفات
_MENTION_RE = re.compile(r"@[\w]{5,}")
# تشكيل + تطويل — تُحذف قبل مطابقة كلمات الفشار
_TASHKEEL_RE = re.compile("[ـًٌٍَُِّْٰ]")

# كلمات الفشار: الفاظ السب والتكفير الشائعة (مطابقة جزئية بعد التطبيع).
# القائمة مقصودة صغيرة وعامة؛ اضف اليها من .قفل الفشار حسب الحاجة.
FUSHAR_WORDS = [
    "كافر",
    "كفرة",
    "تكفير",
    "ملحد",
    "زنديق",
    "كلب",
    "حمار",
    "خنزير",
    "قحبة",
    "شرموطة",
    "منيك",
    "خول",
    "عرص",
    "يلعن",
    "لعنة",
    "وسخ",
    "حقير",
    "كسم",
    "زاني",
]


# ------------------------------------------------------------------ #
# التخزين (gvar): locks_<chat_id> = JSON array من كلمات القفل العربية #
# ------------------------------------------------------------------ #
def _locks_key(chat_id):
    return f"locks_{chat_id}"


def get_group_locks(chat_id):
    """اقرأ الاقفال المفعّلة في مجموعة (قائمة، قد تكون فارغة)."""
    raw = gvarstatus(_locks_key(chat_id))
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except Exception:
        return []
    if not isinstance(data, list):
        return []
    return [x for x in data if x in LOCK_TYPES_SET]


def save_group_locks(chat_id, locks):
    """احفظ قائمة الاقفال (تُزال المكررات والكلمات الغريبة)."""
    locks = [x for x in dict.fromkeys(locks) if x in LOCK_TYPES_SET]
    if locks:
        addgvar(_locks_key(chat_id), json.dumps(locks, ensure_ascii=False))
    else:
        delgvar(_locks_key(chat_id))
    return locks


def _locks_status_text(chat_id, locks=None):
    if locks is None:
        locks = get_group_locks(chat_id)
    if locks:
        body = "\n".join(f"⪼ `{lock}` 🔒" for lock in locks)
    else:
        body = "**⎉╎لا توجد اقفال مفعّلة في هذه المجموعة**"
    return (
        "**⎉╎الاقفـال المفعّلـة حاليـاً :**\n"
        f"{body}\n\n"
        "**⎉╎لـ قفـل نوع :** `.قفل <النوع>`\n"
        "**⎉╎لـ فتـح نوع :** `.فتح <النوع>`\n"
        "**⎉╎الانـواع :** " + "، ".join(f"`{t}`" for t in LOCK_TYPES)
    )


# ------------------------------------------------------------------ #
# ادوات مساعدة                                                        #
# ------------------------------------------------------------------ #
async def _is_group_admin(client, chat_id, user_id):
    """هل المستخدم مشرف/مالك في المجموعة؟ (يعمل للمجموعات العادية والخارقة)."""
    if not user_id:
        return False
    try:
        perms = await client.get_permissions(chat_id, user_id)
        return isinstance(
            perms.participant,
            (
                ChannelParticipantCreator,
                ChannelParticipantAdmin,
                ChatParticipantCreator,
                ChatParticipantAdmin,
            ),
        )
    except Exception as exc:
        LOGS.info(f"Lock engine: get_permissions failed in {chat_id}: {exc}")
        return False


async def _is_group_creator(client, chat_id, user_id):
    if not user_id:
        return False
    try:
        perms = await client.get_permissions(chat_id, user_id)
        return isinstance(
            perms.participant,
            (ChannelParticipantCreator, ChatParticipantCreator),
        )
    except Exception:
        return False


def _has_media(msg):
    """اي وسائط؟ صورة او مستند (فيديو/صوت/ملصق/متحركة/ملف كلها مستند)."""
    return (
        getattr(msg, "photo", None) is not None
        or getattr(msg, "document", None) is not None
    )


def _normalize_text(text):
    return _TASHKEEL_RE.sub("", text or "")


def _classify(msg, active, is_edit=False):
    """حدد اي اقفال تنطبق على هذه الرسالة. يُرجع قائمة باسماء القفل.

    active: مجموعة الاقفال المفعّلة (بعد توسيع «الكل»).
    is_edit: True اذا كانت الرسالة معدّلة (حدث MessageEdited).
    """
    hits = []
    if is_edit:
        # التعديلات لا يُفرض عليها الا قفل تعديل الميديا
        if "تعديل الميديا" in active and _has_media(msg):
            hits.append("تعديل الميديا")
        return hits

    text = getattr(msg, "raw_text", None) or ""
    entities = getattr(msg, "entities", None) or []

    if "الصور" in active and getattr(msg, "photo", None) is not None:
        hits.append("الصور")
    if "المتحركه" in active and getattr(msg, "gif", None) is not None:
        hits.append("المتحركه")
    if "الملصقات" in active and getattr(msg, "sticker", None) is not None:
        hits.append("الملصقات")
    if "الميديا" in active and _has_media(msg):
        hits.append("الميديا")
    if "الروابط" in active and (
        any(
            isinstance(e, (MessageEntityUrl, MessageEntityTextUrl)) for e in entities
        )
        or _URL_RE.search(text)
    ):
        hits.append("الروابط")
    if "المعرفات" in active and (
        any(isinstance(e, MessageEntityMention) for e in entities)
        or _MENTION_RE.search(text)
    ):
        hits.append("المعرفات")
    if "التوجيه" in active and getattr(msg, "fwd_from", None) is not None:
        hits.append("التوجيه")
    if "الانلاين" in active and getattr(msg, "via_bot_id", None) is not None:
        hits.append("الانلاين")
    if "الفشار" in active:
        norm = _normalize_text(text)
        if (
            "🍿" in text
            or "فشار" in norm
            or any(word in norm for word in FUSHAR_WORDS)
        ):
            hits.append("الفشار")
    if "الفارسيه" in active and _PERSIAN_RE.search(text):
        hits.append("الفارسيه")
    if "المميز" in active and any(
        isinstance(e, MessageEntityCustomEmoji) for e in entities
    ):
        hits.append("المميز")
    if "الدردشه" in active and text.strip():
        hits.append("الدردشه")
    return hits


async def _send_temp_message(client, chat_id, text, delay=8):
    """ارسل رسالة تحذير ثم احذفها بعد delay ثوانٍ (حتى لا تملأ المجموعة)."""
    try:
        sent = await client.send_message(chat_id, text, link_preview=False)
        await asyncio.sleep(delay)
        await sent.delete()
    except Exception:
        pass


def _warn_task(event, text):
    asyncio.create_task(
        _send_temp_message(event.client, event.chat_id, text)
    )


# ------------------------------------------------------------------ #
# اوامر القفل / الفتح                                                 #
# ------------------------------------------------------------------ #
@zedub.zed_cmd(
    pattern=r"قفل(?: (.*))?$",
    command=("قفل", plugin_category),
    info={
        "header": "قفل نوع من المحتوى في المجموعة (حذف تلقائي لرسائل غير المشرفين).",
        "الاستخـدام": "{tr}قفل <النوع>  او  {tr}قفل الكل",
    },
    groups_only=True,
)
async def lock_cmd(event):
    """قفل نوع محتوى في المجموعة"""
    arg = (event.pattern_match.group(1) or "").strip()
    arg = re.sub(r"\s+", " ", arg)
    chat_id = event.chat_id
    locks = get_group_locks(chat_id)
    if not arg:
        return await edit_or_reply(
            event,
            "**⎉╎قفل المحتوى في المجموعة**\n\n"
            "**⎉╎الاستخـدام :** `.قفل <النوع>`\n"
            "**⎉╎مثال :** `.قفل الروابط`\n"
            "**⎉╎لـ قفـل الكـل :** `.قفل الكل`\n\n" + _locks_status_text(chat_id, locks),
        )
    if arg == "الكل":
        save_group_locks(chat_id, LOCK_TYPES)
        return await edit_or_reply(
            event, "**⎉╎تم قفـل كـل الانـواع في هذه المجموعة .. بنجـاح ✓**"
        )
    if arg not in LOCK_TYPES_SET:
        return await edit_or_reply(
            event,
            "**⎉╎هـذا النـوع غيـر موجـود .. الانـواع المتاحـة :**\n"
            + "، ".join(f"`{t}`" for t in LOCK_TYPES),
        )
    if arg in locks:
        return await edit_or_reply(
            event, f"**⎉╎قفـل `{arg}` مفعّـل بالفعـل في هذه المجموعة**"
        )
    locks.append(arg)
    save_group_locks(chat_id, locks)
    await edit_or_reply(
        event, f"**⎉╎تم قفـل `{arg}` في هذه المجموعة .. بنجـاح ✓**"
    )


@zedub.zed_cmd(
    pattern=r"فتح(?: (.*))?$",
    command=("فتح", plugin_category),
    info={
        "header": "فتح نوع محتوى كان مقفولاً في المجموعة.",
        "الاستخـدام": "{tr}فتح <النوع>  او  {tr}فتح الكل",
    },
    groups_only=True,
)
async def unlock_cmd(event):
    """فتح نوع محتوى في المجموعة"""
    arg = (event.pattern_match.group(1) or "").strip()
    arg = re.sub(r"\s+", " ", arg)
    chat_id = event.chat_id
    locks = get_group_locks(chat_id)
    if not arg:
        return await edit_or_reply(
            event,
            "**⎉╎فتح المحتوى في المجموعة**\n\n"
            "**⎉╎الاستخـدام :** `.فتح <النوع>`\n"
            "**⎉╎مثال :** `.فتح الروابط`\n"
            "**⎉╎لـ فتـح الكـل :** `.فتح الكل`\n\n" + _locks_status_text(chat_id, locks),
        )
    if arg == "الكل":
        save_group_locks(chat_id, [])
        return await edit_or_reply(
            event, "**⎉╎تم فتـح كـل الانـواع في هذه المجموعة .. بنجـاح ✓**"
        )
    if arg not in LOCK_TYPES_SET:
        return await edit_or_reply(
            event,
            "**⎉╎هـذا النـوع غيـر موجـود .. الانـواع المتاحـة :**\n"
            + "، ".join(f"`{t}`" for t in LOCK_TYPES),
        )
    if arg not in locks:
        return await edit_or_reply(
            event, f"**⎉╎قفـل `{arg}` غيـر مفعّـل اصلاً في هذه المجموعة**"
        )
    locks.remove(arg)
    save_group_locks(chat_id, locks)
    await edit_or_reply(
        event, f"**⎉╎تم فتـح `{arg}` في هذه المجموعة .. بنجـاح ✓**"
    )


# ------------------------------------------------------------------ #
# .البوتات — عرض بوتات المجموعة                                       #
# ------------------------------------------------------------------ #
@zedub.zed_cmd(
    pattern=r"البوتات(?: (.*))?$",
    command=("البوتات", plugin_category),
    info={
        "header": "عرض قائمة بوتات المجموعة.",
        "الاستخـدام": "{tr}البوتات  او  {tr}البوتات <معرف/رابط المجموعة>",
    },
)
async def list_bots(event):
    """عرض بوتات المجموعة"""
    target = (event.pattern_match.group(1) or "").strip()
    if target:
        try:
            chat = await event.client.get_entity(target)
        except Exception:
            return await edit_or_reply(
                event, "**⎉╎تعـذّر العثـور على هـذه المجموعـة .. تأكـد من المعرف او الرابط**"
            )
        if isinstance(chat, User):
            return  # وسيط مستخدم/بوت — يخص أمر إضافة البوت (.البوتات + معرف بوت)
        chat_id = chat.id
        title = getattr(chat, "title", None) or target
    else:
        if not event.is_group:
            return await edit_or_reply(
                event,
                "**⎉╎الاستخـدام :** `.البوتات` داخل مجموعة\n"
                "**⎉╎او :** `.البوتات <معرف/رابط المجموعة>`",
            )
        chat_id = event.chat_id
        chat = await event.get_chat()
        title = getattr(chat, "title", None) or str(chat_id)
    zzevent = await edit_or_reply(event, "**⎉╎جـارِ جلـب بوتـات المجموعـة ...**")
    try:
        bots = await event.client.get_participants(
            chat_id, filter=ChannelParticipantsBots
        )
    except Exception:
        # مجموعات عادية صغيرة: الفلتر غير مدعوم — جلب الكل وفلترة البوتات
        bots = [
            u
            async for u in event.client.iter_participants(chat_id)
            if getattr(u, "bot", False)
        ]
    if not bots:
        return await zzevent.edit(
            f"**⎉╎لا توجـد بوتـات في مجموعـة** `{title}`"
        )
    lines = [f"**⎉╎بوتـات مجموعـة** `{title}` **:**\n"]
    for i, bot in enumerate(bots, 1):
        username = f"@{bot.username}" if getattr(bot, "username", None) else "—"
        name = getattr(bot, "first_name", "") or ""
        lines.append(f"**{i}.** [{name}](tg://user?id={bot.id}) — `{username}` — `{bot.id}`")
    await zzevent.edit("\n".join(lines), link_preview=False)


# ------------------------------------------------------------------ #
# .الاعدادات — عرض اعدادات المجموعة (عرض فقط، بدون تغيير)              #
# ------------------------------------------------------------------ #
@zedub.zed_cmd(
    pattern="الاعدادات$",
    command=("الاعدادات", plugin_category),
    info={
        "header": "عرض اعدادات المجموعة: الاقفال المفعّلة وحالة الاشتراك الاجباري.",
        "الاستخـدام": "{tr}الاعدادات",
    },
    groups_only=True,
)
async def group_settings(event):
    """عرض اعدادات المجموعة"""
    chat_id = event.chat_id
    chat = await event.get_chat()
    title = getattr(chat, "title", None) or str(chat_id)
    locks = get_group_locks(chat_id)
    locks_text = (
        "\n".join(f"⪼ `{lock}` 🔒" for lock in locks)
        if locks
        else "⪼ لا توجد اقفال مفعّلة"
    )
    g_channel = gvarstatus("Custom_G_Channel")
    pm_channel = gvarstatus("Custom_Pm_Channel")
    forcesub = gvarstatus(f"forcesub_{chat_id}")
    text = (
        f"**⎉╎إعـدادات مجموعـة** `{title}`\n"
        f"**⎉╎الايـدي :** `{chat_id}`\n"
        "⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆\n"
        "**⎉╎الاقفـال المفعّلـة :**\n"
        f"{locks_text}\n"
        "⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆\n"
        "**⎉╎الاشتـراك الاجبـاري :**\n"
        f"⪼ قناة اشتراك الكروب : `{g_channel or 'غير مضبوطة'}`\n"
        f"⪼ قناة اشتراك الخاص : `{pm_channel or 'غير مضبوطة'}`\n"
        f"⪼ اشتراك هذه المجموعة : `{forcesub or 'غير مفعّل'}`\n"
    )
    await edit_or_reply(event, text)


# ------------------------------------------------------------------ #
# المراقب: حذف رسائل غير المشرفين المخالفة للاقفال (رسائل جديدة +       #
# تعديلات). forword=True حتى تصلنا الرسائل الموجّهة (قفل التوجيه).      #
# ------------------------------------------------------------------ #
@zedub.zed_cmd(incoming=True, forword=True, func=lambda e: e.is_group)
async def lock_watcher(event):
    chat_id = event.chat_id
    locks = get_group_locks(chat_id)
    if not locks:
        return
    sender_id = event.sender_id
    if not sender_id or sender_id == zedub.uid:
        return
    if await _is_group_admin(event.client, chat_id, sender_id):
        return
    msg = event.message
    if msg is None:
        return
    active = set(locks)
    if "الكل" in active:
        active.update(LOCK_TYPES)
    hits = _classify(msg, active, is_edit=bool(getattr(msg, "edit_date", None)))
    if not hits:
        return
    try:
        await event.delete()
    except Exception as exc:
        LOGS.info(f"Lock engine: could not delete message in {chat_id}: {exc}")
        return
    _warn_task(
        event,
        f"**⎉╎تم مسـح الرسـالة — قفـل `{hits[0]}` مفعّـل في هـذه المجموعـة**",
    )


# ------------------------------------------------------------------ #
# احداث الخدمة: اضافة / دخول / طرد (ChatAction)                        #
# ------------------------------------------------------------------ #
async def _kick_and_warn(event, user_id, lock_name, user_name=None):
    """طرد المستخدم ان امكن (يحتاج صلاحية حظر) والا حذف رسالة الخدمة + تحذير."""
    chat_id = event.chat_id
    kicked = False
    try:
        await event.client.kick_participant(chat_id, user_id)
        kicked = True
    except Exception as exc:
        LOGS.info(f"Lock engine: could not kick {user_id} in {chat_id}: {exc}")
    if not kicked:
        try:
            await event.delete()
        except Exception:
            pass
    who = f"[{user_name}](tg://user?id={user_id})" if user_name else f"`{user_id}`"
    action = "تم طـرده" if kicked else "تعـذّر طـرده (لا توجد صلاحية حظر)"
    _warn_task(
        event,
        f"**⎉╎{who} {action} — قفـل `{lock_name}` مفعّـل في هـذه المجموعـة**",
    )


async def _lock_chataction(event):
    if not event.is_group:
        return
    chat_id = event.chat_id
    locks = get_group_locks(chat_id)
    if not locks:
        return
    active = set(locks)
    if "الكل" in active:
        active.update(LOCK_TYPES)

    action_msg = getattr(event, "action_message", None)
    actor_id = getattr(action_msg, "sender_id", None) if action_msg else None
    me = zedub.uid
    user = getattr(event, "user", None)
    if user is None or user.id == me:
        return
    user_name = getattr(user, "first_name", "") or ""

    # --- اضافة عضو/بوت بواسطة شخص ---
    if event.user_added:
        if actor_id == me:
            return
        if getattr(user, "bot", False):
            # قفل البوتات يمنع حتى المشرفين من اضافة البوتات (حسب وصف القائمة)
            if "البوتات" not in active:
                return
            await _kick_and_warn(event, user.id, "البوتات", user_name)
        else:
            if "الاضافه" not in active:
                return
            if actor_id and await _is_group_admin(event.client, chat_id, actor_id):
                return
            await _kick_and_warn(event, user.id, "الاضافه", user_name)
        return

    # --- دخول برابط الدعوة ---
    if event.user_joined:
        if "الدخول" not in active:
            return
        await _kick_and_warn(event, user.id, "الدخول", user_name)
        return

    # --- طرد عضو بواسطة مشرف: قفل التفليش (المشرف الخائن) ---
    if event.user_kicked:
        if "التفليش" not in active:
            return
        if not actor_id or actor_id == me:
            return
        # لا يمكن تنزيل مالك المجموعة، ولا معنى لتحذيره
        if await _is_group_creator(event.client, chat_id, actor_id):
            return
        if not await _is_group_admin(event.client, chat_id, actor_id):
            return
        # تنزيل المشرف الخائن (نفس نمط «تنزيل مشرف» في الادمن.py:
        # كل الصلاحيات None)
        demoted = False
        try:
            await event.client(
                EditAdminRequest(
                    chat_id,
                    actor_id,
                    ChatAdminRights(
                        add_admins=None,
                        invite_users=None,
                        change_info=None,
                        ban_users=None,
                        delete_messages=None,
                        pin_messages=None,
                    ),
                    "",
                )
            )
            demoted = True
        except Exception as exc:
            LOGS.info(f"Lock engine: could not demote {actor_id} in {chat_id}: {exc}")
        # محاولة اعادة العضو المطرود (افضل جهد)
        try:
            await event.client(InviteToChannelRequest(chat_id, [user.id]))
        except Exception:
            try:
                await event.client(AddChatUserRequest(chat_id, user.id, 0))
            except Exception as exc:
                LOGS.info(
                    f"Lock engine: could not re-add {user.id} in {chat_id}: {exc}"
                )
        _warn_task(
            event,
            f"**⎉╎تحذيـر : المشـرف** [{actor_id}](tg://user?id={actor_id}) "
            f"**قـام بطـرد** [{user_name}](tg://user?id={user.id}) — "
            f"**قفـل `التفليش` مفعّـل**\n"
            f"**⎉╎تم تنزيلـه من الاشـراف :** {'نعم ✓' if demoted else 'لا — لا توجد صلاحية'}",
        )
        return


zedub.add_event_handler(_lock_chataction, events.ChatAction())
