# Mido ®
# Ported from ZED (ZedThon) — سبام.py (.بسبام only)
# NOTE: the rest of upstream سبام.py is NOT ported — Mido already has
# the same functions in التكرار.py: .تسبام = .وسبام (letter-by-letter),
# .سبام (word spam), .تكرار delay-spam = .مكرر, and media repeat
# (.بكسبام) = .كرر/.مكرر بالرد على الميديا.
# FIX (typo): upstream had `for i in range(zel, counter)` — `zel` is the
# event object, so the loop always crashed; fixed to `range(counter)`
# like the sibling .سبام handler. The odd fixed-slice count parsing
# (counter = int(text[9:13])) is kept exactly as upstream.

import asyncio

from . import zedub

plugin_category = "الخدمات"


@zedub.zed_cmd(
    pattern="بسبام",
    command=("بسبام", plugin_category),
    info={
        "header": "تكرار رسالة بعدد معين",
        "الاستخدام": "{tr}بسبام + العدد + الرسالة",
    },
)
async def _(zel):
    if not zel.text[0].isalpha() and zel.text[0] not in ("/", "#", "@", "!"):
        message = zel.text
        counter = int(message[9:13])
        spam_message = str(zel.text[13:])
        for i in range(counter):
            await zel.respond(spam_message)
        await zel.delete()
