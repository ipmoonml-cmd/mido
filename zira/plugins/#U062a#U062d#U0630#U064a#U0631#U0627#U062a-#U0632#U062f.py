# Mido ®
# Ported from ZED (تحذيرات.py).
# Commands: .احذر, .حذف التحذير

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "المجموعه"

from ..sql_helper import warns_sql as sql

"""
©Zed : @ZedThon
  - Warns Code For Zed
  - Commends: .warn, .warns, .resetwarns
"""
import html

@zedub.zed_cmd(
    pattern=r"احذر$",
    command=("احذر", plugin_category),
    info={"header": "لـ احذر", "الاستخـدام": "{tr}احذر"},
)
async def _(event):
    if event.fwd_from:
        return
    reply_message = await event.get_reply_message()
    if not reply_message:
        return await edit_or_reply(event, "**❈╎ يرجى الرد على رسالة المستخدم لعرض تحذيراته**")
    result = sql.get_warns(reply_message.sender_id, event.chat_id)
    if result and result[0] != 0:
        num_warns, reasons = result
        limit, soft_warn = sql.get_warn_setting(event.chat_id)
        if reasons:
            text = "This user has {}/{} تحذيرات, for the following reasons:".format(
                num_warns, limit
            )
            text += "\r\n"
            text += reasons
            await event.edit(text)
        else:
            await edit_or_reply(
                event,
                "this user has {} / {} warning, but no reasons for any of them.".format(
                    num_warns, limit
                ),
            )
    else:
        await edit_or_reply(event, "this user hasn't got any warnings!")

@zedub.zed_cmd(
    pattern=r"حذف التحذير$",
    command=("حذف التحذير", plugin_category),
    info={"header": "لـ حذف التحذير", "الاستخـدام": "{tr}حذف التحذير"},
)
async def _(event):
    if event.fwd_from:
        return
    reply_message = await event.get_reply_message()
    if not reply_message:
        return await edit_or_reply(event, "**❈╎ يرجى الرد على رسالة المستخدم لحذف تحذيراته**")
    sql.reset_warns(reply_message.sender_id, event.chat_id)
    await edit_or_reply(event, "Warnings have been reset!")

