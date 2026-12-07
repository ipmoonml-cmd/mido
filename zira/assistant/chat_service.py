"""Chat-connection service for the assistant bot.

The assistant bot's ONLY service: connect a user to chat with the owner
(button "💬 تواصل شات") or with a named account ("توصل مع @اسم").
Messages are only relayed while a chat session is open (see bot_pms.py).
"""

import re

from telethon import Button
from telethon.events import CallbackQuery
from telethon.utils import get_display_name

from zira import Config, zedub

from ..core.logger import logging
from ..sql_helper.bot_blacklists import check_is_black_list
from ..sql_helper.bot_starters import get_all_starters
from ..sql_helper.chat_sessions_sql import (
    close_session,
    get_open_sessions,
    get_session,
    is_session_open,
    open_session,
)

LOGS = logging.getLogger(__name__)

plugin_category = "البوت"


def _owner_name():
    """Display name of the owner (session account), for messages."""
    try:
        if zedub.me is not None:
            return get_display_name(zedub.me)
    except Exception:
        pass
    if Config.OWNER_USERNAME:
        return f"@{Config.OWNER_USERNAME}"
    return "المالك"


@zedub.tgbot.on(CallbackQuery(data=b"chat_connect"))
async def chat_connect_cb(c_q: CallbackQuery):
    user = await c_q.get_sender()
    if is_session_open(user.id):
        return await c_q.answer("أنت متصل بالفعل بالمالك 💬", alert=False)
    owner_name = _owner_name()
    open_session(
        user.id,
        get_display_name(user),
        user.username,
        Config.OWNER_ID,
        owner_name,
    )
    usernaam = f"@{user.username}" if user.username else "لايوجد"
    try:
        await zedub.tgbot.send_message(
            Config.OWNER_ID,
            f"**💬 محادثة جديدة**"
            f"\n\n**الاسم:** {get_display_name(user)}"
            f"\n**الايدي:** `{user.id}`"
            f"\n**اليوزر:** {usernaam}",
            buttons=[
                [Button.inline("❌ إنهاء المحادثة", data=f"chat_end_{user.id}")]
            ],
        )
    except Exception as e:
        LOGS.error(str(e))
    await c_q.answer(f"✅ تم توصيلك بـ {owner_name}", alert=False)
    await c_q.edit(
        f"✅ تم توصيلك بـ {owner_name} — اكتب رسالتك دلوقتي وهيوصله ردك هنا.",
        buttons=[[Button.inline("❌ إنهاء المحادثة", data=b"chat_end")]],
    )


@zedub.bot_cmd(
    pattern=r"^توصل مع\s+(.+)$", incoming=True, func=lambda e: e.is_private
)
async def chat_connect_named(event):
    chat = await event.get_chat()
    if check_is_black_list(chat.id):
        return
    name = event.pattern_match.group(1).strip().lstrip("@").strip()
    if not name:
        return await event.reply("اكتب اسم الحساب بعد الأمر — مثال: توصل مع @اسم")
    owner_name = _owner_name()
    owner_username = (Config.OWNER_USERNAME or "").lower()
    target_id = None
    target_name = None
    if (
        name.lower() == owner_username
        or name == str(Config.OWNER_ID)
        or name == owner_name
    ):
        target_id = Config.OWNER_ID
        target_name = owner_name
    else:
        for starter in get_all_starters() or []:
            starter_username = (starter.username or "").lower()
            if name.lower() == starter_username or name == (starter.first_name or ""):
                target_id = int(starter.user_id)
                target_name = starter.first_name
                break
    if target_id is None:
        return await event.reply(
            "مش لاقي الحساب ده — لازم يكون دخل البوت الأول (أو يكون المالك)."
        )
    if is_session_open(chat.id):
        return await event.reply(
            "أنت متصل بالفعل — أنهِ المحادثة الحالية الأول (/end)."
        )
    open_session(
        chat.id,
        get_display_name(chat),
        chat.username,
        target_id,
        target_name,
    )
    requester_naam = f"@{chat.username}" if chat.username else "لايوجد"
    try:
        await zedub.tgbot.send_message(
            target_id,
            f"**💬 محادثة جديدة**"
            f"\n\n**الاسم:** {get_display_name(chat)}"
            f"\n**الايدي:** `{chat.id}`"
            f"\n**اليوزر:** {requester_naam}",
            buttons=[
                [Button.inline("❌ إنهاء المحادثة", data=f"chat_end_{chat.id}")]
            ],
        )
    except Exception as e:
        LOGS.error(str(e))
    await event.reply(
        f"✅ تم توصيلك بـ {target_name} — اكتب رسالتك دلوقتي وهيوصله ردك هنا.",
        buttons=[[Button.inline("❌ إنهاء المحادثة", data=b"chat_end")]],
    )


@zedub.tgbot.on(CallbackQuery(data=b"chat_end"))
async def chat_end_cb(c_q: CallbackQuery):
    user = await c_q.get_sender()
    row = get_session(user.id)
    if row is None or not is_session_open(user.id):
        return await c_q.answer("مفيش محادثة مفتوحة", alert=False)
    target_id = row.target_id if row.target_id is not None else Config.OWNER_ID
    close_session(user.id)
    await c_q.answer("تم إنهاء المحادثة ❌", alert=False)
    await c_q.edit("تم إنهاء المحادثة ❌")
    try:
        await zedub.tgbot.send_message(
            target_id,
            f"❌ **أنهى {get_display_name(user)} المحادثة**"
            f"\n**الايدي:** `{user.id}`",
        )
    except Exception as e:
        LOGS.error(str(e))


@zedub.tgbot.on(CallbackQuery(data=re.compile(br"chat_end_([0-9]+)")))
async def chat_end_partner_cb(c_q: CallbackQuery):
    user_id = int(c_q.pattern_match.group(1))
    row = get_session(user_id)
    if row is None or not is_session_open(user_id):
        return await c_q.answer("المحادثة دي مش مفتوحة", alert=False)
    sender = await c_q.get_sender()
    target_id = row.target_id if row.target_id is not None else Config.OWNER_ID
    # only the chat partner (target) or the owner may end it from this button
    if sender.id != target_id and sender.id != Config.OWNER_ID:
        return await c_q.answer("دي مش محادثتك", alert=False)
    close_session(user_id)
    await c_q.answer("تم إنهاء المحادثة ❌", alert=False)
    await c_q.edit(f"تم إنهاء المحادثة مع {row.first_name}")
    try:
        await zedub.tgbot.send_message(
            user_id, f"{get_display_name(sender)} أنهى المحادثة ❌"
        )
    except Exception as e:
        LOGS.error(str(e))


@zedub.bot_cmd(pattern=r"^/end$", incoming=True, func=lambda e: e.is_private)
async def chat_end_cmd(event):
    chat = await event.get_chat()
    row = get_session(chat.id)
    if row is None or not is_session_open(chat.id):
        return await event.reply("مفيش محادثة مفتوحة")
    target_id = row.target_id if row.target_id is not None else Config.OWNER_ID
    close_session(chat.id)
    await event.reply("تم إنهاء المحادثة ❌")
    try:
        await zedub.tgbot.send_message(
            target_id,
            f"❌ **أنهى {get_display_name(chat)} المحادثة**"
            f"\n**الايدي:** `{chat.id}`",
        )
    except Exception as e:
        LOGS.error(str(e))


@zedub.bot_cmd(pattern=r"^/المحادثات$", from_users=Config.OWNER_ID)
async def chat_sessions_cmd(event):
    sessions = get_open_sessions()
    if not sessions:
        return await event.reply("مفيش محادثات مفتوحة دلوقتي")
    lines = ["**💬 المحادثات المفتوحة:**"]
    for row in sessions:
        usernaam = f"@{row.username}" if row.username else "لايوجد"
        tname = row.target_name or "المالك"
        tid = row.target_id if row.target_id is not None else Config.OWNER_ID
        lines.append(
            f"• **{row.first_name}** (`{row.user_id}`) → **{tname}** (`{tid}`) — {row.started_at}"
        )
    await event.reply("\n".join(lines))
