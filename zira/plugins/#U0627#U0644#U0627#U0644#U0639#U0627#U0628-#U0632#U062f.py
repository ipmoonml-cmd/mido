# Mido ®
# Ported from ZED (الالعاب.py) — .قدم only.
# The ⚽️ emoji alternative is NOT ported: Mido's نرد.py already has a football
# dice handler for ⚽️ (same behavior). This adds only the Arabic word .قدم.

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "التسليه"

from telethon.tl.types import InputMediaDice


@zedub.zed_cmd(
    pattern=r"قدم(?:\s|$)([1-5])?",
    command=("قدم", plugin_category),
    info={"header": "لـ قدم", "الاستخـدام": "{tr}قدم [1-5]"},
)
async def _(event):
    if event.fwd_from:
        return
    reply_message = event
    if event.reply_to_msg_id:
        reply_message = await event.get_reply_message()
    emoticon = "⚽️"
    input_str = event.pattern_match.group(1)
    await event.delete()
    r = await reply_message.reply(file=InputMediaDice(emoticon=emoticon))
    if input_str:
        try:
            required_number = int(input_str)
            while r.media.value != required_number:
                await r.delete()
                r = await reply_message.reply(file=InputMediaDice(emoticon=emoticon))
        except BaseException:
            pass
    else:
        if event.sender_id == event.client.uid:
            await event.edit(file=InputMediaDice(emoticon=emoticon))
        else:
            await event.reply(file=InputMediaDice(emoticon=emoticon))
