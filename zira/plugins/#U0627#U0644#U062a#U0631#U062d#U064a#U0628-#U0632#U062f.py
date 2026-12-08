# Mido ®
# Ported from ZED (الترحيب.py).
# Commands: .حذف ترحيب

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "المجموعه"

from ..sql_helper.welcome_sql import rm_welcome_setting

"""
©zed : @ZedThon
  - Welcome Code For Zed
  - Add Welcome Commend   : .ترحيب
  - list Welcome Commend  : .الترحيب
  - Remove Welcome Commend: .حذف ترحيب
"""

from telethon import events

@zedub.zed_cmd(
    pattern=r"حذف ترحيب$",
    command=("حذف ترحيب", plugin_category),
    info={"header": "لـ حذف ترحيب", "الاستخـدام": "{tr}حذف ترحيب"},
)
async def del_welcome(event):
    if event.fwd_from:
        return
    if rm_welcome_setting(event.chat_id) is True:
        await edit_or_reply(
            event,
            "** ⪼ تم حـذف الترحيب في هـذه الدردشـه 𓆰،**",
        )
    else:
        await edit_or_reply(
            event,
            "** ⪼ ليس هناك اي ترحــيب فـي الـدردشــة 𓆰،**",
        )

