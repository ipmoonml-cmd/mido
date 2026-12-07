# Mido ®
# Ported from Zed-Thon (كروب2.py — .الاحصائيات, stats display only).
# Command: .الاحصائيات — group member breakdown by last-seen status.
# NOT ported on purpose: upstream also banned members by category when
# the argument contained letters (y/m/w/o/q/r/b/d) — a typo in the
# argument would mass-ban members. Mido already has proper ban commands.

from telethon.tl.types import (
    UserStatusEmpty,
    UserStatusLastMonth,
    UserStatusLastWeek,
    UserStatusOffline,
    UserStatusOnline,
    UserStatusRecently,
)

from ..core.managers import edit_or_reply
from . import zedub

plugin_category = "المجموعه"


@zedub.zed_cmd(
    pattern=r"الاحصائيات$",
    command=("الاحصائيات", plugin_category),
    info={
        "header": "لـ عـرض احصائيـات اعضـاء الكـروب حسـب اخـر ظهـور",
        "الاستخـدام": "{tr}الاحصائيات",
    },
)
async def _(event):
    if event.fwd_from:
        return
    if event.is_private:
        return False
    p = 0
    b = 0
    d = 0
    m = 0
    n = 0
    y = 0
    w = 0
    o = 0
    q = 0
    r = 0
    et = await edit_or_reply(event, "**↫ البحث في قوائم المشاركين ⇲**")
    async for i in event.client.iter_participants(event.chat_id):
        p += 1
        if isinstance(i.status, UserStatusEmpty):
            y += 1
        if isinstance(i.status, UserStatusLastMonth):
            m += 1
        if isinstance(i.status, UserStatusLastWeek):
            w += 1
        if isinstance(i.status, UserStatusOffline):
            o += 1
        if isinstance(i.status, UserStatusOnline):
            q += 1
        if isinstance(i.status, UserStatusRecently):
            r += 1
        if i.bot:
            b += 1
        elif i.deleted:
            d += 1
        elif i.status is None:
            n += 1
    await et.edit(
        "𓆰 𝑺𝑶𝑼𝑹𝑪𝑬 Mido  - 𝑮𝑹𝑼𝑶𝑷 𝑫𝑨𝑻𝑨 𓆪\n𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n"
        f"**⌔∮ العدد : ** {p} مستخدم \n"
        f"**⌔∮ الحسابات المحذوفه :** {d}\n"
        f"**⌔∮ اخر ظهور منذ زمن طويل :** {y}\n"
        f"**⌔∮ اخر ظهور منذ شهر :** {m}\n"
        f"**⌔∮ اخر ظهور منذ اسبوع :** {w}\n"
        f"**⌔∮ متصل :** {q}\n"
        f"**⌔∮ غير متصل :** {o}\n"
        f"**⌔∮ اخر ظهور منذ قليل :** {r}\n"
        f"**⌔∮ البوتات :** {b}\n"
        "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻"
    )
