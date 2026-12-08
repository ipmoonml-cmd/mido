# Mido - تسليه3 (animations)
# Source (read-only): ZED userbot/plugins/animations/تسليه3.py
# Only the commands that Mido does NOT already have are ported here:
#   .deploy  - fake Heroku deploy animation
# ALREADY IN MIDO - NOT duplicated here:
#   .نجمه .مكعبات .مطر .تفريغ .فليم .احبك .طائره .شرطه .النضام الشمسي
#   (in zira/plugins/التسليه.py - same patterns, same animations)
#   .jio (in zira/plugins/تسليه زد.py - same JIO network-boosting animation;
#   the تسليه3 copy was removed during the full-merge reconciliation because
#   the identical pattern would have fired both handlers at once)

import asyncio

from . import mention, zedub
from ..core.managers import edit_or_reply

plugin_category = "الترفيه"


@zedub.zed_cmd(
    pattern="deploy$",
    command=("deploy", plugin_category),
    info={
        "header": "انيميشن تنصيب وهمي على هيروكو",
        "الاستخدام": "{tr}deploy",
    },
)
async def _(event):
    if event.fwd_from:
        return
    animation_interval = 3
    animation_ttl = range(12)
    event = await edit_or_reply(event, "`Deploying...`")
    animation_chars = [
        "**Heroku Connecting To Latest Github Build **",
        f"**Build started by user** {mention}",
        f"**Deploy** `535a74f0` **by user** {mention}",
        "**Restarting Heroku Server...**",
        "**State changed from up to starting**",
        "**Stopping all processes with SIGTERM**",
        "**Process exited with** `status 143`",
        "**Starting process with command** `python3 -m zira`",
        "**State changed from starting to up**",
        "__INFO:Mido:Logged in__",
        "__INFO:Mido:Successfully loaded all plugins__",
        "**Build Succeeded**",
    ]
    for i in animation_ttl:
        await asyncio.sleep(animation_interval)
        await event.edit(animation_chars[i % 12])
