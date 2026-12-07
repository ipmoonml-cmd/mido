# Mido ®
# Ported from Zed-Thon (شرح.py).
# Commands: .شرح <plugin|command> (info about a plugin or a command,
# via Mido's own zira/core/cmdinfo.py helpers) | .المراكز (Telegram
# data-center list + nearest DC).
# ZED's .الانلاين was NOT ported (Mido has no HELPTYPE gvar, so it
# would be a no-op).

from telethon import functions

from ..core.cmdinfo import plugininfo
from ..core.managers import edit_or_reply
from . import zedub

plugin_category = "الادوات"


@zedub.zed_cmd(
    pattern=r"شرح(?: |$)(.*)",
    command=("شرح", plugin_category),
    info={
        "header": "لـ عـرض شـرح اوامـر بلجـن او امـر معيـن",
        "الاستخـدام": "{tr}شرح + اسم البلجن او الامر",
    },
)
async def info(event):
    if event.fwd_from:
        return
    plugin = event.pattern_match.group(1).strip()
    if not plugin:
        await edit_or_reply(
            event,
            "**⌔╎اكتب اسم البلجن او الامر بعد الامر**\n**⌔╎مثال :** `.شرح ترجمه`",
        )
        return
    outstr = await plugininfo(plugin, event, flag=None)
    if outstr:
        await edit_or_reply(event, outstr)


@zedub.zed_cmd(
    pattern=r"المراكز$",
    command=("المراكز", plugin_category),
    info={
        "header": "لـ عـرض مراكـز بيانـات تيليجـرام واقربهـا اليـك",
        "الاستخـدام": "{tr}المراكز",
    },
)
async def dc(event):
    if event.fwd_from:
        return
    result = await event.client(functions.help.GetNearestDcRequest())
    result = (
        f"**البلد : **{result.country}\n"
        f"**أقرب مركز بيانات : **{result.nearest_dc}\n"
        f"**هذا مركز البيانات : **{result.this_dc}\n\n"
        "**مراكز البيانات :**\n"
        "**DC1 : **Miami FL, USA\n"
        "**DC2 : **Amsterdam, NL\n"
        "**DC3 : **Miami FL, USA\n"
        "**DC4 : **Amsterdam, NL\n"
        "**DC5 : **Singapore, SG"
    )
    await edit_or_reply(event, result)
