# Mido ®
# Ported from ZED (القائمه السوداء.py).
# Commands: .منع كلمه, .الكلمات المحظوره

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "المجموعه"

from ..sql_helper import blacklist_sql as sql
import io

from ..Config import Config

# blacklist code for zed by @ZedThon

"""اوامر المنع
.منع كلمه
.الكلمات المحظوره
.الغاء منع"""

import re

from telethon import events

@zedub.zed_cmd(
    pattern=r"منع كلمه ((.|\n)*)",
    command=("منع كلمه", plugin_category),
    info={"header": "لـ منع كلمه", "الاستخـدام": "{tr}منع كلمه"},
)
async def on_add_black_list(event):
    text = event.pattern_match.group(1)
    to_blacklist = list(
        {trigger.strip() for trigger in text.split("\n") if trigger.strip()}
    )

    for trigger in to_blacklist:
        sql.add_to_blacklist(event.chat_id, trigger.lower())
    await edit_or_reply(
        event,
        "** - ◁︱تم منع الڪلمه {} ༗**".format(len(to_blacklist)),
    )

@zedub.zed_cmd(
    pattern=r"الكلمات المحظوره$",
    command=("الكلمات المحظوره", plugin_category),
    info={"header": "لـ الكلمات المحظوره", "الاستخـدام": "{tr}الكلمات المحظوره"},
)
async def on_view_blacklist(event):
    all_blacklisted = sql.get_chat_blacklist(event.chat_id)
    OUT_STR = "𓆩 𝑺𝑼𝑶𝑹𝑪𝑬 𝙕𝞝𝘿𝙏𝙃𝙊𝙉  -  𝑩𝑳𝑨𝑪𝑲𝑳𝑰𝑺𝑻 𓆪\n 𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n**⪼ قائمه الكلمات المحظوره :**\n"
    if len(all_blacklisted) > 0:
        for trigger in all_blacklisted:
            OUT_STR += f"⪼ {trigger} 𓆰.\n"
    else:
        OUT_STR = "𓆩 𝑺𝑶𝑼𝑹𝑪𝑬 𝙕𝞝𝘿𝙏𝙃𝙊𝙉  -  𝑩𝑳𝑨𝑪𝑲𝑳𝑰𝑺𝑻 𓆪\n 𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n** - ◁︱لا توجد ڪلمات محظوره قم باضافة ڪلمه من خلال امر**. `.منع كلمه` 𓆰."
    if len(OUT_STR) > Config.MAX_MESSAGE_SIZE_LIMIT:
        with io.BytesIO(str.encode(OUT_STR)) as out_file:
            out_file.name = "blacklist.text"
            await event.client.send_file(
                event.chat_id,
                out_file,
                force_document=True,
                allow_cache=False,
                caption="Blacklists in the Current Chat",
                reply_to=event,
            )
            await event.delete()
    else:
        await edit_or_reply(event, OUT_STR)

