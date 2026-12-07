# Mido ®
# Ported from Zed-Thon (مده.py + المده.py).
# Commands: .مده | .المده — bot uptime.
# Adapted: Mido's get_readable_time is async, StartTime comes from zira.plugins.

import time

from ..core.managers import edit_or_reply
from ..helpers.functions.utils import get_readable_time
from . import StartTime, mention, zedub

plugin_category = "الادوات"


@zedub.zed_cmd(
    pattern=r"(مده|المده)$",
    command=("مده", plugin_category),
    info={
        "header": "لـ عـرض مـدة تشغيـل البـوت",
        "الاستخـدام": "{tr}مده",
    },
)
async def tim(lon):
    icst = await get_readable_time((time.time() - StartTime))
    await edit_or_reply(
        lon, f"⌔∮ مستخدم البوت : \n  - {mention} \n⌔∮ مدة تشغيل البوت : \n  - {icst}"
    )
