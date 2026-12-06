# Mido - Mido
# Copyright (C) 2023 Mido . All Rights Reserved
#
# This file is a part of < https://github.com/Mido/Mido/ >
# PLease read the GNU Affero General Public License in
# <https://www.github.com/Mido/Mido/blob/zira/LICENSE/>.

import asyncio
import os
import shutil

from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id
from . import zedub

plugin_category = "الادوات"


@zedub.zed_cmd(pattern="لمتحركه$")
async def zelzal_gif(event):
    reply_message = await event.get_reply_message()
    if not reply_message or not reply_message.media:
        return await edit_or_reply(event, "**- بالـرد ع فيديـو حمبـي 🧸🎈**")
    zed = await edit_or_reply(event, "**⎉╎جـارِ تحويـل الفيديـو لـ متحـركة ...**")
    workdir = os.path.join(Config.TMP_DOWNLOAD_DIRECTORY, f"togif_{event.id}")
    os.makedirs(workdir, exist_ok=True)
    try:
        video_path = await event.client.download_media(
            reply_message, file=workdir
        )
        if not video_path:
            return await zed.edit("**- تعـذر تحميـل الفيديـو ؟!**")
        gif_path = os.path.join(workdir, "output.gif")
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-y",
            "-i",
            video_path,
            "-vf",
            "fps=10,scale=480:-1:flags=lanczos,"
            "split[s0][s1];[s0]palettegen=max_colors=256[p];[s1][p]paletteuse",
            "-loop",
            "0",
            gif_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            await asyncio.wait_for(proc.wait(), timeout=120)
        except asyncio.TimeoutError:
            proc.kill()
            return await zed.edit("**- انتهـت المهلـه أثنـاء التحويـل ؟!**")
        if proc.returncode != 0 or not os.path.exists(gif_path):
            return await zed.edit("**- فشـل تحويـل الفيديـو لـ متحـركه ؟!**")
        await event.client.send_file(
            event.chat_id,
            gif_path,
            caption="**⎉╎تم التحويل لمتحركه .. بنجاح 🎆**",
            reply_to=await reply_id(event),
        )
        await zed.delete()
    except Exception as e:  # noqa: BLE001
        await zed.edit(f"**- حدث خطأ أثناء التحويل ؟!**\n`{e}`")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
