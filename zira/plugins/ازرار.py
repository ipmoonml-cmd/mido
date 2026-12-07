# Mido ®
# Ported from Zed-Thon (ازرار.py).
# Commands: .كول (send message with URL buttons via the assistant bot)
# | .كوول (same via assistant-bot inline query — needs inline mode ON
# in BotFather for @jjrbrbot; currently OFF, so it falls back to a
# plain send with a note).
# Adapted: zedub.tgbot is guarded (None when the assistant bot is absent);
# inline query results are checked before use.

import re

from telethon import Button

from ..core.managers import edit_delete, edit_or_reply
from . import zedub

plugin_category = "الادوات"

BTN_URL_REGEX = re.compile(
    r"(\[([^\[]+?)\]\<buttonurl:(?:/{0,2})(.+?)(:same)?\>)"
)


def build_keyboard(buttons):
    keyb = []
    for btn in buttons:
        if btn[2] == "same":
            keyb[-1].append(Button.url(btn[1], btn[0]))
        else:
            keyb.append([Button.url(btn[1], btn[0])])
    return keyb


def _parse_buttons(message):
    note_data = ""
    buttons = []
    if message:
        raw_text = message
        text = raw_text
        for m in BTN_URL_REGEX.finditer(text):
            if m.group(3) == "noformat":
                text = text.replace(m.group(0), "")
                continue
            text = text.replace(m.group(0), "")
            btn = (m.group(3).replace(" ", ""), m.group(2), m.group(4))
            buttons.append(btn)
        note_data = text
    return note_data, buttons


@zedub.zed_cmd(
    pattern=r"كول ?(.*)",
    command=("كول", plugin_category),
    info={
        "header": "لـ ارسـال رسالـة بازرار رابط عـن طريـق البـوت المساعـد",
        "الاستخـدام": "{tr}كول نص [الزر]<buttonurl:الرابط>",
    },
)
async def tgbot_send(event):
    if event.fwd_from:
        return
    if zedub.tgbot is None:
        return await edit_delete(event, "**❈╎البوت المساعد غير متصل**", time=5)
    reply_to = event.reply_to_msg_id or None
    input_str = event.pattern_match.group(1)
    reply_msg = await event.get_reply_message()
    if reply_msg:
        if input_str:
            note_data, buttons = _parse_buttons(input_str)
        else:
            note_data, buttons = _parse_buttons(reply_msg.text)
        reply_to = reply_msg.id
    else:
        note_data, buttons = _parse_buttons(input_str)
    if not note_data and not buttons:
        return await edit_delete(event, "**❈╎اكتب نصا او رد على رسالة**", time=5)
    keyboard = build_keyboard(buttons) if buttons else None
    try:
        await zedub.tgbot.send_message(
            event.chat_id,
            note_data,
            buttons=keyboard,
            reply_to=reply_to,
            parse_mode="md",
            link_preview=False,
        )
    except Exception as exc:
        return await edit_delete(event, f"**❈╎فشل الارسال :** `{exc}`", time=5)
    await event.delete()


@zedub.zed_cmd(
    pattern=r"كوول ?(.*)",
    command=("كوول", plugin_category),
    info={
        "header": "لـ ارسـال رسالـة بازرار رابط عـن طريـق الانلايـن",
        "الاستخـدام": "{tr}كوول نص [الزر]<buttonurl:الرابط>",
    },
)
async def inline_send(event):
    if event.fwd_from:
        return
    if zedub.tgbot is None:
        return await edit_delete(event, "**❈╎البوت المساعد غير متصل**", time=5)
    reply_to = event.reply_to_msg_id or None
    input_str = event.pattern_match.group(1)
    reply_msg = await event.get_reply_message()
    if reply_msg:
        note_data, buttons = (
            _parse_buttons(input_str) if input_str else _parse_buttons(reply_msg.text)
        )
        reply_to = reply_msg.id
    else:
        note_data, buttons = _parse_buttons(input_str)
    if not note_data and not buttons:
        return await edit_delete(event, "**❈╎اكتب نصا او رد على رسالة**", time=5)
    keyboard = build_keyboard(buttons) if buttons else None
    try:
        me = await zedub.tgbot.get_me()
        results = await event.client.inline_query(me.username, note_data)
        if not results:
            raise ValueError("no inline results (inline mode may be OFF)")
        await results[0].click(event.chat_id, reply_to=reply_to, hide_via=True)
    except Exception:
        # Inline mode is OFF in BotFather for @jjrbrbot — fall back to a
        # direct send from the assistant bot instead of failing silently.
        try:
            await zedub.tgbot.send_message(
                event.chat_id,
                note_data,
                buttons=keyboard,
                reply_to=reply_to,
                parse_mode="md",
                link_preview=False,
            )
        except Exception as exc:
            return await edit_delete(event, f"**❈╎فشل الارسال :** `{exc}`", time=5)
    await event.delete()
