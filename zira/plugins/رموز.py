# Mido ®
# Ported from Zed-Thon (رموز.py).
# Command: .رموز — random symbol.
# Fix vs upstream: random.choics (typo, would crash) -> random.choice.

import asyncio
import random

from ..core.managers import edit_or_reply
from . import zedub

plugin_category = "التسليه"

Ulodya = [
    "𓄂",
    "⇲",
    "𖦼",
    "❒",
    "༕",
    "༗",
    "",
    "༗",
    "⌭",
]


@zedub.zed_cmd(
    pattern=r"رموز$",
    command=("رموز", plugin_category),
    info={
        "header": "لـ عـرض رمـز عشوائـي",
        "الاستخـدام": "{tr}رموز",
    },
)
async def zed(zel):
    Ulo = random.choice(Ulodya)
    await zel.edit("**وجع انتظر...**")
    await asyncio.sleep(3)
    await edit_or_reply(zel, Ulo)
