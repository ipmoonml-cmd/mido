# Created by @Jisan7509

import random
import re


from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import _zedutils, reply_id
from . import zedub
from zira.helpers.utils.http import aget, apost

plugin_category = "البحث"


@zedub.zed_cmd(
    pattern=r"متحركه(?:\s|$)([\s\S]*)",
    command=("متحركه", plugin_category),
    info={
        "header": "Sends random gifs",
        "usage": "Search and send your desire gif randomly and in bulk",
        "examples": [
            "{tr}gifs cat",
            "{tr}gifs cat ; <1-20>",
        ],
    },
)
async def some(event):
    """Sends random gifs of your query"""
    inpt = event.pattern_match.group(1)
    reply_to_id = await reply_id(event)
    if not inpt:
        await edit_delete(event, "`Give an input to search...`")
    count = 1
    if ";" in inpt:
        inpt, count = inpt.split(";")
    try:
        count = int(count)
    except (TypeError, ValueError):
        count = 1
    if count < 1 or count > 20:
        count = 1
    zedevent = await edit_or_reply(event, "`Sending gif....`")
    # Giphy's homepage API key is gone, so search Tenor directly (no key).
    res = await aget(
        f"https://tenor.com/search/{inpt.strip()}-gifs",
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
        },
    )
    gif_urls = list(
        dict.fromkeys(
            re.findall(
                r"https://media\.tenor\.com/[^\"\\ ]*?\.gif", res.text
            )
        )
    )
    if not gif_urls:
        return await edit_delete(
            zedevent, "**- لم أجـد متحركـات عـن هـذه الكلمـه ؟!**"
        )
    rlist = random.sample(gif_urls, min(count, len(gif_urls)))
    for gif_url in rlist:
        nood = await event.client.send_file(
            event.chat_id,
            gif_url,
            reply_to=reply_to_id,
        )
        await _zedutils.unsavegif(event, nood)
    await zedevent.delete()
