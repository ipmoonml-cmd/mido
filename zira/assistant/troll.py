import json
import os
import re

from telethon.events import CallbackQuery

from zira import zedub


@zedub.tgbot.on(CallbackQuery(data=re.compile(b"troll_(.*)")))
async def on_plug_in_callback_query_handler(event):
    timestamp = int(event.pattern_match.group(1).decode("UTF-8"))
    if os.path.exists("./zira/troll.txt"):
        jsondata = json.load(open("./zira/troll.txt"))
        try:
            message = jsondata[f"{timestamp}"]
            userid = message["userid"]
            ids = {int(userid), int(zedub.uid)}
            if event.query.user_id in ids:
                reply_pop_up_alert = message["text"]
            else:
                reply_pop_up_alert = (
                    "مطـي الرسـاله مـو الك 🧑🏻‍🦯🦓"
                )
        except (KeyError, ValueError, TypeError):
            reply_pop_up_alert = "- عـذراً .. هذه الرسـالة لم تعد موجـوده في سيـرفرات Mido"
    else:
        reply_pop_up_alert = "- عـذراً .. هذه الرسـالة لم تعد موجـوده في سيـرفرات Mido"
    await event.answer(reply_pop_up_alert, cache_time=0, alert=True)
