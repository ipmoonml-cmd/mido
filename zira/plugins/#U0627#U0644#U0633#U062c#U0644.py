# Mido ®
# Ported from ZED (السجل.py).
# Commands: .رسائلي الاخيره

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "المجموعه"

#ZedThon

import asyncio

@zedub.zed_cmd(
    pattern=r"رسائلي الاخيره ?(.*)",
    command=("رسائلي الاخيره", plugin_category),
    info={"header": "لـ رسائلي الاخيره", "الاستخـدام": "{tr}رسائلي الاخيره"},
)
async def _(event):
    if event.fwd_from:
        return
    if event.pattern_match.group(1):
        try:
            ics = int(event.pattern_match.group(1))
            input_str = ics
        except Exception:
            input_str = 5
    else:
        input_str = 5
    c = await event.get_chat()
    if c.admin_rights or c.creator:
        a = await event.client.get_admin_log(
            event.chat_id, limit=input_str, search="", edit=False, delete=True
        )
        for i in a:
            await event.reply(i.original.action.message)
    else:
        event = await edit_or_reply(
            event, "`You need administrative permissions in order to do this command`"
        )
        await asyncio.sleep(3)
        await event.delete()

