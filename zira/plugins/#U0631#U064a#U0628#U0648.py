# Mido ®
# Ported from ZED (ريبو.py) — .رابط التنصيب.
# ZED's link (t.me/ZedThon/105) replaced with Mido's repo.

from . import zedub

from ..core.managers import edit_or_reply
from . import mention

plugin_category = "البوت"

REPO_URL = "https://github.com/ipmoonml-cmd/mido"

REPO_TEXT = "**⌔∮ اهلا عزيزي - {} \n⌔∮ رابط التنصيب - [اضغط هنا]({})**"


@zedub.zed_cmd(
    pattern=r"رابط التنصيب$",
    command=("رابط التنصيب", plugin_category),
    info={
        "header": "لـ رابط تنصيب السورس",
        "الاستخـدام": "{tr}رابط التنصيب",
    },
)
async def _(event):
    await edit_or_reply(event, REPO_TEXT.format(mention, REPO_URL))
