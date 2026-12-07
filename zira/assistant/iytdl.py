""" Download Youtube Video / Audio in a User friendly interface """
# --------------------------- #
#   Modded ytdl by code-rgb   #
# --------------------------- #

import asyncio
import glob
import io
import os
import re
import shutil
from pathlib import Path
from time import time

import ujson
from telethon import Button, types
from telethon.events import CallbackQuery
from telethon.utils import get_attributes
from wget import download

from zira import zedub

from ..Config import Config
from ..core import check_owner, pool
from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply
from ..helpers import post_to_telegraph, progress, reply_id
from ..helpers.functions.utube import (
    MAX_YT_FILESIZE,
    _mp3Dl,
    _tubeDl,
    download_button,
    get_choice_by_id,
    get_yt_video_id,
    get_ytthumb,
    yt_search_btns,
    yt_search_entries,
)
from ..plugins import BOTLOG_CHATID

LOGS = logging.getLogger(__name__)
BASE_YT_URL = "https://www.youtube.com/watch?v="
YOUTUBE_REGEX = re.compile(
    r"(?:youtube\.com|youtu\.be)/(?:[\w-]+\?v=|embed/|v/|shorts/)?([\w-]{11})"
)
PATH = "./zira/cache/ytsearch.json"
plugin_category = "البوت"

_CLUTTER_RE = re.compile(
    r"\s*[\(\[][^\)\]]*(official|lyric|lyrics|music video|official video|official audio|audio|video|hd|4k)[^\)\]]*[\)\]]",
    re.IGNORECASE,
)


def clean_song_title(title: str) -> str:
    """Just the song name: drop YouTube clutter like '(Official Music Video)'
    and the '｜' duplicate, keep 'Artist - Title'."""
    title = (title or "").strip()
    for sep in ("｜", "│", "|"):
        if sep in title:
            title = title.split(sep, 1)[0]
    title = _CLUTTER_RE.sub("", title)
    title = re.sub(r"\s+", " ", title).strip(" -–—")
    return title or "audio"


def _is_playlist_url(url: str) -> bool:
    """True for YouTube playlist links — only single videos are supported."""
    url = (url or "").lower()
    return ("youtube.com" in url or "youtu.be" in url) and "list=" in url


def _cleanup_temp_dir(starttime) -> None:
    """Remove the yt-dlp working dir for one download (partial files too)."""
    shutil.rmtree(os.path.join(Config.TEMP_DIR, str(starttime)), ignore_errors=True)


async def _download_song_audio(event, quality):
    "تحميل صوت من يوتيوب مباشرة بالجودة المطلوبة."
    reply = await event.get_reply_message()
    reply_to_id = await reply_id(event)
    input_str = event.pattern_match.group(1)
    input_url = None
    if input_str:
        input_url = (input_str).strip()
    elif reply and reply.text:
        input_url = (reply.text).strip()
    if not input_url:
        return await edit_delete(event, "**- بالـرد ع رابـط او كتـابة اسم الاغنية مـع الامـر**")
    if _is_playlist_url(input_url):
        return await edit_delete(
            event, "**- قوائم التشغيل غير مدعومة — أرسل رابط فيديو واحد أو اسم أغنية**"
        )
    # لو رابط يوتيوب استخدمه مباشرة، ولو اسم اغنية ابحث عنه وخد اول نتيجة
    vid_id = get_yt_video_id(input_url)
    if vid_id:
        yt_url = BASE_YT_URL + vid_id
        title = clean_song_title(input_url)
        duration = ""
        zedevent = await edit_or_reply(
            event, f"**⌔╎جـارِ تحميـل الصـوت 🎧:** `{title}`"
        )
    else:
        zedevent = await edit_or_reply(
            event, f"**⌔╎جـارِ البحـث فـي اليوتيـوب عـن 🎵:** `'{input_url}'`"
        )
        results = await yt_search_entries(input_url, limit=1)
        if not results:
            return await zedevent.edit("**⌔╎عـذراً .. لم اجد اي نتائـج**")
        yt_url = results[0]["link"]
        title = clean_song_title(results[0].get("title") or input_url)
        duration = results[0].get("duration") or ""
        await zedevent.edit(f"**⌔╎جـارِ تحميـل الصـوت 🎧:** `{title}`")
    startTime = time()
    retcode = await _mp3Dl(url=yt_url, starttime=startTime, uid=quality)
    if retcode != 0:
        _cleanup_temp_dir(startTime)
        return await zedevent.edit(str(retcode))
    _fpath = ""
    thumb_pic = None
    for _path in glob.glob(os.path.join(Config.TEMP_DIR, str(startTime), "*")):
        if _path.lower().endswith((".jpg", ".png", ".webp")):
            thumb_pic = _path
        else:
            _fpath = _path
    if not _fpath:
        _cleanup_temp_dir(startTime)
        return await edit_delete(zedevent, "**⌔╎اووبـس .. لم يتـم إيجـاد المطلـوب ؟!**")
    if os.path.getsize(_fpath) > MAX_YT_FILESIZE:
        _cleanup_temp_dir(startTime)
        return await edit_delete(
            zedevent, "**⌔╎الملف أكبر من الحد المسموح (2GB) — جرّب جودة أخف**"
        )
    # سمّي الملف بالاسم النضيف بس (من غير زحمة اليوتيوب) عشان يظهر كده في تيليجرام
    safe_name = re.sub(r'[\\/:*?"<>|]', "", title).strip() or "audio"
    clean_path = os.path.join(os.path.dirname(_fpath), safe_name + ".mp3")
    if clean_path != _fpath:
        try:
            os.rename(_fpath, clean_path)
            _fpath = clean_path
        except OSError:
            pass
    await zedevent.edit(
        f"**╮ ❐ جـارِ التحضيـر للـرفع انتظـر ...𓅫╰**:\n**🎧 {title}**"
    )
    if not thumb_pic:
        vid = get_yt_video_id(yt_url)
        if vid:
            thumb_pic = str(await pool.run_in_thread(download)(await get_ytthumb(vid)))
    attributes, mime_type = get_attributes(str(_fpath))
    ul = io.open(Path(_fpath), "rb")
    uploaded = await event.client.fast_upload_file(
        file=ul,
        progress_callback=lambda d, t: asyncio.get_running_loop().create_task(
            progress(
                d,
                t,
                zedevent,
                startTime,
                "trying to upload",
                file_name=os.path.basename(Path(_fpath)),
            )
        ),
    )
    ul.close()
    media = types.InputMediaUploadedDocument(
        file=uploaded,
        mime_type=mime_type,
        attributes=attributes,
        force_file=False,
        thumb=await event.client.upload_file(thumb_pic) if thumb_pic else None,
    )
    # الكابشن: اسم الاغنية بس، من غير أي كتابة جنبه
    await event.client.send_file(
        event.chat_id,
        file=media,
        caption=title,
        supports_streaming=True,
        reply_to=reply_to_id,
        parse_mode="html",
    )
    for _path in [_fpath, thumb_pic]:
        try:
            if _path:
                os.remove(_path)
        except OSError:
            pass
    _cleanup_temp_dir(startTime)
    await zedevent.delete()


@zedub.zed_cmd(
    pattern=r"يوت(?:\s|$)([\s\S]*)",
    command=("يوت", plugin_category),
    info={
        "header": "تحميل مقطع صوتي من يوتيوب.",
        "description": "لتحميل اغنية من يوتيوب كملف صوتي مباشرة.",
        "usage": "{tr}يوت اسم الاغنية او {tr}يوت رابط يوتيوب",
    },
)
async def iytdl_inline(event):
    "تحميل صوت من يوتيوب مباشرة (أعلى جودة 320k)."
    await _download_song_audio(event, "320")


@zedub.zed_cmd(
    pattern=r"بحث(?:\s|$)([\s\S]*)",
    command=("بحث", plugin_category),
    info={
        "header": "تحميل اغنية من يوتيوب بجودة خفيفة.",
        "description": "لتحميل اغنية من يوتيوب بجودة خفيفة وتحميل أسرع.",
        "usage": "{tr}بحث اسم الاغنية",
    },
)
async def search_song_light(event):
    "تحميل صوت من يوتيوب بجودة خفيفة (أسرع)."
    await _download_song_audio(event, "128")


async def _download_video(event):
    "تحميل فيديو من يوتيوب مباشرة (بالاسم او الرابط)."
    reply = await event.get_reply_message()
    reply_to_id = await reply_id(event)
    input_str = event.pattern_match.group(1)
    input_url = None
    if input_str:
        input_url = (input_str).strip()
    elif reply and reply.text:
        input_url = (reply.text).strip()
    if not input_url:
        return await edit_delete(event, "**- بالـرد ع رابـط او كتـابة اسم المقطع مـع الامـر**")
    if _is_playlist_url(input_url):
        return await edit_delete(
            event, "**- قوائم التشغيل غير مدعومة — أرسل رابط فيديو واحد أو اسم مقطع**"
        )
    # لو رابط يوتيوب استخدمه مباشرة، ولو اسم مقطع ابحث عنه وخد اول نتيجة
    vid_id = get_yt_video_id(input_url)
    if vid_id:
        yt_url = BASE_YT_URL + vid_id
        title = clean_song_title(input_url)
        zedevent = await edit_or_reply(
            event, f"**⌔╎جـارِ تحميـل الفيديـو 🎬:** `{title}`"
        )
    else:
        zedevent = await edit_or_reply(
            event, f"**⌔╎جـارِ البحـث فـي اليوتيـوب عـن 🎬:** `'{input_url}'`"
        )
        results = await yt_search_entries(input_url, limit=1)
        if not results:
            return await zedevent.edit("**⌔╎عـذراً .. لم اجد اي نتائـج**")
        yt_url = results[0]["link"]
        title = clean_song_title(results[0].get("title") or input_url)
        await zedevent.edit(f"**⌔╎جـارِ تحميـل الفيديـو 🎬:** `{title}`")
    startTime = time()
    fmt, _disp = get_choice_by_id("mp4", "v")
    retcode = await _tubeDl(url=yt_url, starttime=startTime, uid=fmt)
    if retcode != 0:
        _cleanup_temp_dir(startTime)
        return await zedevent.edit(str(retcode))
    _fpath = ""
    thumb_pic = None
    for _path in glob.glob(os.path.join(Config.TEMP_DIR, str(startTime), "*")):
        if _path.lower().endswith((".jpg", ".png", ".webp")):
            thumb_pic = _path
        else:
            _fpath = _path
    if not _fpath:
        _cleanup_temp_dir(startTime)
        return await edit_delete(zedevent, "**⌔╎اووبـس .. لم يتـم إيجـاد المطلـوب ؟!**")
    if os.path.getsize(_fpath) > MAX_YT_FILESIZE:
        _cleanup_temp_dir(startTime)
        return await edit_delete(
            zedevent, "**⌔╎الملف أكبر من الحد المسموح (2GB) — جرّب جودة أخف**"
        )
    # سمّي الملف بالاسم النضيف بس (من غير زحمة اليوتيوب) عشان يظهر كده في تيليجرام
    safe_name = re.sub(r'[\\/:*?"<>|]', "", title).strip() or "video"
    ext = os.path.splitext(_fpath)[1] or ".mp4"
    clean_path = os.path.join(os.path.dirname(_fpath), safe_name + ext)
    if clean_path != _fpath:
        try:
            os.rename(_fpath, clean_path)
            _fpath = clean_path
        except OSError:
            pass
    await zedevent.edit(
        f"**╮ ❐ جـارِ التحضيـر للـرفع انتظـر ...𓅫╰**:\n**🎬 {title}**"
    )
    if not thumb_pic:
        vid = get_yt_video_id(yt_url)
        if vid:
            thumb_pic = str(await pool.run_in_thread(download)(await get_ytthumb(vid)))
    attributes, mime_type = get_attributes(str(_fpath))
    ul = io.open(Path(_fpath), "rb")
    uploaded = await event.client.fast_upload_file(
        file=ul,
        progress_callback=lambda d, t: asyncio.get_running_loop().create_task(
            progress(
                d,
                t,
                zedevent,
                startTime,
                "trying to upload",
                file_name=os.path.basename(Path(_fpath)),
            )
        ),
    )
    ul.close()
    media = types.InputMediaUploadedDocument(
        file=uploaded,
        mime_type=mime_type,
        attributes=attributes,
        force_file=False,
        thumb=await event.client.upload_file(thumb_pic) if thumb_pic else None,
    )
    # الكابشن: اسم المقطع بس، من غير أي كتابة جنبه
    await event.client.send_file(
        event.chat_id,
        file=media,
        caption=title,
        supports_streaming=True,
        reply_to=reply_to_id,
        parse_mode="html",
    )
    for _path in [_fpath, thumb_pic]:
        try:
            if _path:
                os.remove(_path)
        except OSError:
            pass
    _cleanup_temp_dir(startTime)
    await zedevent.delete()


@zedub.zed_cmd(
    pattern=r"فيديو(?:\s|$)([\s\S]*)",
    command=("فيديو", plugin_category),
    info={
        "header": "تحميل مقطع فيديو من يوتيوب.",
        "description": "لتحميل مقطع فيديو من يوتيوب مباشرة.",
        "usage": "{tr}فيديو اسم المقطع او {tr}فيديو رابط يوتيوب",
    },
)
async def download_video_cmd(event):
    "تحميل فيديو من يوتيوب مباشرة."
    await _download_video(event)


@zedub.tgbot.on(
    CallbackQuery(
        data=re.compile(rb"^ytdl_download_(.*)_([\d]+|mkv|mp4|mp3)(?:_(a|v))?")
    )
)
@check_owner
async def ytdl_download_callback(c_q: CallbackQuery):  # sourcery no-metrics
    yt_code = (
        str(c_q.pattern_match.group(1).decode("UTF-8"))
        if c_q.pattern_match.group(1) is not None
        else None
    )
    choice_id = (
        str(c_q.pattern_match.group(2).decode("UTF-8"))
        if c_q.pattern_match.group(2) is not None
        else None
    )
    downtype = (
        str(c_q.pattern_match.group(3).decode("UTF-8"))
        if c_q.pattern_match.group(3) is not None
        else None
    )
    if str(choice_id).isdigit():
        choice_id = int(choice_id)
        if choice_id == 0:
            await c_q.answer("🔄  جـارِ ...", alert=False)
            await c_q.edit(buttons=(await download_button(yt_code)))
            return
    startTime = time()
    choice_str, disp_str = get_choice_by_id(choice_id, downtype)
    media_type = "فيديو" if downtype == "v" else "مقطع صوتي"
    callback_continue = f"جار تحميل {media_type} يرجى الانتظار"
    callback_continue += f"\n\nصيغـة الملـف : {disp_str}"
    await c_q.answer(callback_continue, alert=True)
    upload_msg = await c_q.client.send_message(
        BOTLOG_CHATID, "**⌔╎جـارِ الـرفـع ...**"
    )
    yt_url = BASE_YT_URL + yt_code
    await c_q.edit(
        f"<b>⌔╎جـارِ تحميـل 🎧 {media_type} ...</b>\n\n  <a href={yt_url}>  <b>⌔╎الـرابـط 📎</b></a>\n🎚 <b>⌔╎الصيغـه </b> : {disp_str}",
        parse_mode="html",
    )
    if downtype == "v":
        retcode = await _tubeDl(url=yt_url, starttime=startTime, uid=choice_str)
    else:
        retcode = await _mp3Dl(url=yt_url, starttime=startTime, uid=choice_str)
    if retcode != 0:
        _cleanup_temp_dir(startTime)
        return await upload_msg.edit(str(retcode))
    _fpath = ""
    thumb_pic = None
    for _path in glob.glob(os.path.join(Config.TEMP_DIR, str(startTime), "*")):
        if _path.lower().endswith((".jpg", ".png", ".webp")):
            thumb_pic = _path
        else:
            _fpath = _path
    if not _fpath:
        _cleanup_temp_dir(startTime)
        await edit_delete(upload_msg, "**⌔╎اووبـس .. لم يتـم إيجـاد المطلـوب ؟!**")
        return
    if not thumb_pic:
        thumb_pic = str(await pool.run_in_thread(download)(await get_ytthumb(yt_code)))
    attributes, mime_type = get_attributes(str(_fpath))
    ul = io.open(Path(_fpath), "rb")
    uploaded = await c_q.client.fast_upload_file(
        file=ul,
        progress_callback=lambda d, t: asyncio.get_running_loop().create_task(
            progress(
                d,
                t,
                c_q,
                startTime,
                "trying to upload",
                file_name=os.path.basename(Path(_fpath)),
            )
        ),
    )
    ul.close()
    media = types.InputMediaUploadedDocument(
        file=uploaded,
        mime_type=mime_type,
        attributes=attributes,
        force_file=False,
        thumb=await c_q.client.upload_file(thumb_pic) if thumb_pic else None,
    )
    uploaded_media = await c_q.client.send_file(
        BOTLOG_CHATID,
        file=media,
        caption=f"<b>⌔╎الاسـم : </b><code>{os.path.basename(Path(_fpath))}</code>",
        parse_mode="html",
    )
    await upload_msg.delete()
    await c_q.edit(
        text=f"<b>⌔╎الـرابـط 📎: </b> <a href={yt_url}><b>{os.path.basename(Path(_fpath))}</b></a>",
        file=uploaded_media.media,
        parse_mode="html",
    )
    for _path in [_fpath, thumb_pic]:
        try:
            if _path:
                os.remove(_path)
        except OSError:
            pass
    _cleanup_temp_dir(startTime)


@zedub.tgbot.on(
    CallbackQuery(data=re.compile(b"^ytdl_(listall|back|next|detail)_([a-z0-9]+)_(.*)"))
)
@check_owner
async def ytdl_callback(c_q: CallbackQuery):
    choosen_btn = (
        str(c_q.pattern_match.group(1).decode("UTF-8"))
        if c_q.pattern_match.group(1) is not None
        else None
    )
    data_key = (
        str(c_q.pattern_match.group(2).decode("UTF-8"))
        if c_q.pattern_match.group(2) is not None
        else None
    )
    page = (
        str(c_q.pattern_match.group(3).decode("UTF-8"))
        if c_q.pattern_match.group(3) is not None
        else None
    )
    if not os.path.exists(PATH):
        return await c_q.answer(
            "عملية البحث غير دقيقة يرجى اختيار عنوان صحيح وحاول مجددا",
            alert=True,
        )
    with open(PATH) as f:
        view_data = ujson.load(f)
    search_data = view_data.get(data_key)
    total = len(search_data) if search_data is not None else 0
    if total == 0:
        return await c_q.answer(
            "يرجى البحث مرة اخرى لم يتم العثور على نتائج دقيقة", alert=True
        )
    if choosen_btn == "back":
        index = int(page) - 1
        del_back = index == 1
        await c_q.answer()
        back_vid = search_data.get(str(index))
        await c_q.edit(
            text=back_vid.get("message"),
            file=await get_ytthumb(back_vid.get("video_id")),
            buttons=yt_search_btns(
                del_back=del_back,
                data_key=data_key,
                page=index,
                vid=back_vid.get("video_id"),
                total=total,
            ),
            parse_mode="html",
        )
    elif choosen_btn == "next":
        index = int(page) + 1
        if index > total:
            return await c_q.answer("هذا كل ما يمكنني عرضه", alert=True)
        await c_q.answer()
        front_vid = search_data.get(str(index))
        await c_q.edit(
            text=front_vid.get("message"),
            file=await get_ytthumb(front_vid.get("video_id")),
            buttons=yt_search_btns(
                data_key=data_key,
                page=index,
                vid=front_vid.get("video_id"),
                total=total,
            ),
            parse_mode="html",
        )
    elif choosen_btn == "listall":
        await c_q.answer("العرض تغير الى :  📜  اللستة", alert=False)
        list_res = "".join(
            search_data.get(vid_s).get("list_view") for vid_s in search_data
        )

        telegraph = await post_to_telegraph(
            f"يتم عرض {total} من الفيديوهات على اليوتيوب حسب طلبك ...",
            list_res,
        )
        await c_q.edit(
            file=await get_ytthumb(search_data.get("1").get("video_id")),
            buttons=[
                (
                    Button.url(
                        "↗️  اضغط للتحميل",
                        url=telegraph,
                    )
                ),
                (
                    Button.inline(
                        "📰  عرض التفاصيل",
                        data=f"ytdl_detail_{data_key}_{page}",
                    )
                ),
            ],
        )
    else:  # Detailed
        index = 1
        await c_q.answer("تم تغيير العرض الى:  📰  التفاصيل", alert=False)
        first = search_data.get(str(index))
        await c_q.edit(
            text=first.get("message"),
            file=await get_ytthumb(first.get("video_id")),
            buttons=yt_search_btns(
                del_back=True,
                data_key=data_key,
                page=index,
                vid=first.get("video_id"),
                total=total,
            ),
            parse_mode="html",
        )
