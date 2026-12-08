# Mido - بينترست (download via .ترست)
# Source (read-only): ZED userbot/plugins/بينترست.py
# Mido adaptations:
#   - `pyquery` is imported lazily inside the helper: a missing library can
#     never break plugin loading; the command replies with a clear Arabic
#     message instead. (pyquery 2.1.0 IS installed in the local venv.)
#   - REMOVED upstream's `os.system("pip3 install pyquery")` at import time.
#   - Fixed upstream bug: when no link was given it replied "send the
#     command + link" but then carried on and crashed trying to download
#     an empty URL. It now returns early.
#   - The download service / parsing can fail (third-party site); failures
#     now reply with a clear Arabic message instead of crashing.
# NOTE: Mido already has `.بنترست` (zira/plugins/التحميل.py) for Pinterest
# downloads - this file ports ZED's DIFFERENT command `.ترست` (different
# pattern, different backend), so both coexist.

import asyncio
import re

import requests

from . import zedub
from ..core.managers import edit_or_reply

plugin_category = "extra"


def get_download_url(link):
    """Resolve a Pinterest link to a direct download URL (or None)."""
    try:
        from pyquery import PyQuery as pq
    except ImportError:
        return None
    try:
        post_request = requests.post(
            "https://www.expertsphp.com/download.php",
            data={"url": link},
            timeout=30,
        )
        post_request.raise_for_status()
    except Exception:
        return None
    try:
        request_content = post_request.content
        str_request_content = str(request_content, "utf-8")
        download_url = pq(str_request_content)("table.table-condensed")("tbody")(
            "td"
        )("a").attr("href")
    except Exception:
        return None
    return download_url


@zedub.zed_cmd(
    pattern=r"ترست?(?:\s|$)([\s\S]*)",
    command=("ترست", plugin_category),
    info={
        "header": "لـ تحميـل مقاطـع الفيـديـو والصـور مـن موقـع بنترست عبـر الرابـط",
        "الاسـتخـدام": "{tr}ترست + رابط",
        "مثــال": "{tr}ترست https://pin.it/xxxx",
    },
)
async def _(event):
    text = event.pattern_match.group(1) or ""
    links = re.findall(r"\bhttps?://.*\.\S+", text)
    try:
        await event.delete()
    except Exception:
        pass
    if not links:
        msg = await event.respond("**ارسل الامـر + الرابـط ... 🧸🎈**")
        await asyncio.sleep(2)
        await msg.delete()
        return
    status = await event.respond("**╮•⎚ جـارِ التحميل ... 🧸🎈**")
    download_url = get_download_url(links[0])
    if not download_url:
        return await status.edit(
            "**- تعذر تحميل الرابط من بنترست ؟!**\n"
            "**- تأكد من الرابط، أو أن خدمة التحميل متاحة الآن**\n"
            "**- جرّب أيضاً الأمر** `.بنترست` **+ الرابط**"
        )
    try:
        await event.client.send_file(event.chat_id, download_url)
    except Exception as e:  # noqa: BLE001
        return await status.edit(
            "**- تعذر ارسال الملف ؟!**\n"
            f"`{e}`"
        )
    await status.delete()
