# Mido - Mido
# Copyright (C) 2023 Mido . All Rights Reserved
#
# This file is a part of < https://github.com/Mido/Mido/ >
# PLease read the GNU Affero General Public License in
# <https://www.github.com/Mido/Mido/blob/zira/LICENSE/>.

import os
import re
import shutil

from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..helpers.functions.utube import social_download
from ..helpers.utils import reply_id
from . import zedub

plugin_category = "البحث"

URL_RE = re.compile(r"https?://[^\s<>\"']+")


async def _find_url(event, arg):
    """URL from the command argument or from the replied message."""
    if arg:
        match = URL_RE.search(arg)
        if match:
            return match.group(0)
    reply = await event.get_reply_message()
    if reply and reply.text:
        match = URL_RE.search(reply.text)
        if match:
            return match.group(0)
    return None


@zedub.zed_cmd(
    pattern=r"تيك(?:\s|$)([\s\S]*)",
    command=("تيك", plugin_category),
    info={
        "header": "لـ تحميـل مقـاطع الفيديـو مـن تيـك تـوك",
        "الاستخـدام": "{tr}تيك + رابط او بالـرد ع رابط",
        "مثــال": "{tr}تيك https://www.tiktok.com/@user/video/123",
    },
)
async def zelzal_tiktok(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**⎉╎بالـࢪد ؏ــلى رابـط تيـك تـوك**\n`.تيك + الرابط`"
        )
    status = await edit_or_reply(event, "**╮ ❐ جـارِ التحميـل مـن تيـك تـوك ...𓅫╰**")
    workdir = os.path.join(
        Config.TMP_DOWNLOAD_DIRECTORY, "social_dl", str(event.id)
    )
    try:
        files, info, error = await social_download(url, workdir=workdir)
        if error or not files:
            return await status.edit(
                f"**- عذراً .. فشل التحميل ؟!**\n`{error or 'لا يوجد ملف'}`"
            )
        title = ((info or {}).get("title") or "").strip()
        caption = f"**⎉╎تيـك تـوك 🎬\n{title}**" if title else "**⎉╎تيـك تـوك 🎬**"
        reply_to = await reply_id(event)
        for i, file in enumerate(files[:5]):
            await event.client.send_file(
                event.chat_id,
                file,
                caption=caption if i == 0 else None,
                reply_to=reply_to if i == 0 else None,
            )
        await status.delete()
    except Exception as e:  # noqa: BLE001 - show the failure instead of crashing
        await status.edit(f"**- حدث خطأ أثناء التحميل ؟!**\n`{e}`")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
