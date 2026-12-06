# Mido - Mido
# Copyright (C) 2023 Mido . All Rights Reserved
#
# This file is a part of < https://github.com/Mido/Mido/ >
# PLease read the GNU Affero General Public License in
# <https://www.github.com/Mido/Mido/blob/zira/LICENSE/>.

import asyncio
import os
import shutil

from PIL import Image

from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id
from . import zedub

plugin_category = "الادوات"


@zedub.zed_cmd(pattern="لمتحرك[ةه]$")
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


@zedub.zed_cmd(pattern="لفيد$")
async def zelzal_tovid(event):
    """تحويل الميديا المردود عليها (صورة / ملصق / متحركه / فيديو) إلى فيديو mp4.

    الصورة الثابتة تتحول لفيديو 3 ثواني، والمتحركة (gif / webp متحرك)
    تتحول كما هي، والفيديو mp4 يُرسل مباشرة بدون إعادة ترميز.
    """
    reply_message = await event.get_reply_message()
    if not reply_message or not reply_message.media:
        return await edit_or_reply(
            event, "**- بالـرد ع صـوره او ملصـق او متحركـه حمبـي 🧸🎈**"
        )
    zed = await edit_or_reply(event, "**⎉╎جـارِ تحويـل الميديـا لـ فيديـو ...**")
    workdir = os.path.join(Config.TMP_DOWNLOAD_DIRECTORY, f"tovid_{event.id}")
    os.makedirs(workdir, exist_ok=True)
    try:
        media_path = await event.client.download_media(
            reply_message, file=workdir
        )
        if not media_path:
            return await zed.edit("**- تعـذر تحميـل الميديـا ؟!**")
        ext = os.path.splitext(media_path)[1].lower()
        if ext == ".tgs":
            return await zed.edit(
                "**- الملصقـات المتحـركة (tgs) غير مدعومـة للتحويـل لـ فيديـو ؟!**"
            )
        video_path = os.path.join(workdir, "output.mp4")
        if ext == ".mp4":
            # فيديو جاهز .. يُرسل مباشرة بدون إعادة ترميز
            video_path = media_path
        else:
            if ext == ".gif":
                cmd = [
                    "ffmpeg", "-y", "-i", media_path,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", video_path,
                ]
            elif ext == ".webp":
                try:
                    with Image.open(media_path) as im:
                        animated = getattr(im, "n_frames", 1) > 1
                except Exception:
                    animated = False
                if animated:
                    cmd = [
                        "ffmpeg", "-y", "-i", media_path,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", video_path,
                    ]
                else:
                    cmd = [
                        "ffmpeg", "-y", "-loop", "1", "-i", media_path,
                        "-c:v", "libx264", "-t", "3", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", video_path,
                    ]
            elif ext in (".jpg", ".jpeg", ".png"):
                cmd = [
                    "ffmpeg", "-y", "-loop", "1", "-i", media_path,
                    "-c:v", "libx264", "-t", "3", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", video_path,
                ]
            else:
                # أي صيغة فيديو / ميديا أخرى .. تحويل عام لـ mp4
                cmd = [
                    "ffmpeg", "-y", "-i", media_path,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-movflags", "+faststart", video_path,
                ]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            try:
                await asyncio.wait_for(proc.wait(), timeout=120)
            except asyncio.TimeoutError:
                proc.kill()
                return await zed.edit("**- انتهـت المهلـه أثنـاء التحويـل ؟!**")
            if proc.returncode != 0 or not os.path.exists(video_path):
                return await zed.edit("**- فشـل تحويـل الميديـا لـ فيديـو ؟!**")
        await event.client.send_file(
            event.chat_id,
            video_path,
            caption="**⎉╎تم التحويل لفيديو .. بنجاح 🎆**",
            reply_to=await reply_id(event),
            supports_streaming=True,
        )
        await zed.delete()
    except Exception as e:  # noqa: BLE001
        await zed.edit(f"**- حدث خطأ أثناء التحويل ؟!**\n`{e}`")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
