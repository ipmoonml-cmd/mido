# Mido - Mido
# Copyright (C) 2022 Mido . All Rights Reserved
#
# This file is a part of < https://github.com/Mido/Mido/ >
# PLease read the GNU Affero General Public License in
# <https://www.github.com/Mido/Mido/blob/master/LICENSE/>.

#الملف محمي بحقوق الملكيـه الخـاصه بـ GNU Affero General Public License
#So تخمـط الملف ابلـع سـورسك بانـد

import asyncio
import html as html_lib
import os
import re
import shutil
from datetime import datetime

from telethon.utils import guess_extension

from . import zedub
from ..Config import Config
from zira.helpers.utils.http import aget

BROWSER_UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}


async def _bing_image_urls(query, limit=5):
    """Direct image URLs from Bing image search (no API key needed)."""
    try:
        resp = await aget(
            "https://www.bing.com/images/search",
            params={"q": query, "FORM": "HDRSC2"},
            headers=BROWSER_UA,
        )
    except Exception:  # noqa: BLE001
        return []
    if resp.status_code != 200:
        return []
    page = html_lib.unescape(resp.text)
    urls = re.findall(r'"murl":"(https?://[^"]+)"', page)
    seen = set()
    out = []
    for url in urls:
        if url not in seen:
            seen.add(url)
            out.append(url)
        if len(out) >= limit:
            break
    return out


async def _wallhaven_urls(query, limit=5):
    """Full-size wallpaper URLs from the Wallhaven public API (no key)."""
    try:
        resp = await aget(
            "https://wallhaven.cc/api/v1/search",
            params={"q": query, "sorting": "relevance"},
            headers=BROWSER_UA,
        )
    except Exception:  # noqa: BLE001
        return []
    if resp.status_code != 200:
        return []
    try:
        data = resp.json()
    except Exception:  # noqa: BLE001
        return []
    return [
        item["path"]
        for item in (data.get("data") or [])[:limit]
        if item.get("path")
    ]


async def _download_images(event, query, urls, kind):
    """Download up to ``len(urls)`` images and send them, then clean up."""
    if not urls:
        await event.edit(
            f"**- اووبـس .. لم استطـع ايجـاد {kind} عـن {query} ؟!**\n"
            "**- حـاول مجـدداً واكتـب الكلمـه بشكـل صحيح**"
        )
        return
    start = datetime.now()
    folder = os.path.join(
        Config.TMP_DOWNLOAD_DIRECTORY, f"images_{event.id}"
    )
    os.makedirs(folder, exist_ok=True)
    paths = []
    try:
        for i, url in enumerate(urls):
            try:
                resp = await aget(url, headers=BROWSER_UA)
            except Exception:  # noqa: BLE001
                continue
            if resp.status_code != 200 or not resp.content:
                continue
            ext = guess_extension(resp.headers.get("Content-Type") or "") or ".jpg"
            path = os.path.join(folder, f"{i}{ext}")
            with open(path, "wb") as file:
                file.write(resp.content)
            paths.append(path)
        if not paths:
            await event.edit(
                f"**- اووبـس .. لم استطـع تحميـل {kind} عـن {query} ؟!**"
            )
            return
        await event.reply(file=paths)
        ms = (datetime.now() - start).seconds
        await event.edit(
            f"**- اكتمـل البحث عـن {query} في {ms} ثانيـه ✓**",
            link_preview=False,
        )
        await asyncio.sleep(5)
        await event.delete()
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@zedub.zed_cmd(pattern="صور (.*)")
async def _(event):
    if event.fwd_from:
        return
    query = event.pattern_match.group(1).strip()
    await event.edit("**╮ ❐ جـاري البحث عن الصـور  ...𓅫╰**")
    urls = await _bing_image_urls(query, limit=5)
    await _download_images(event, query, urls, "صـور")


@zedub.zed_cmd(pattern="خلفيات (.*)")
async def _(event):
    if event.fwd_from:
        return
    query = event.pattern_match.group(1).strip()
    await event.edit("**╮ ❐ جـاري البحث عن خلفيـات  ...𓅫╰**")
    urls = await _wallhaven_urls(query, limit=5)
    if not urls:
        urls = await _bing_image_urls(f"{query} wallpaper", limit=5)
    await _download_images(event, query, urls, "خلفيـات")
