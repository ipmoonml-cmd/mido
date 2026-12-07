import os
import re
import shutil
import urllib.request
from ..utils.http import aget
from collections import defaultdict

import ujson
import yt_dlp
from telethon import Button
from yt_dlp.utils import DownloadError, ExtractorError, GeoRestrictedError

from ...Config import Config
from ...core import pool
from ...core.logger import logging
from ..aiohttp_helper import AioHttp
from ..progress import humanbytes
from .functions import sublists

LOGS = logging.getLogger(__name__)
BASE_YT_URL = "https://www.youtube.com/watch?v="
YOUTUBE_REGEX = re.compile(
    r"(?:youtube\.com|youtu\.be)/(?:[\w-]+\?v=|embed/|v/|shorts/)?([\w-]{11})"
)
PATH = "./zira/cache/ytsearch.json"

# yt-dlp guards: never pull a playlist, never hang forever, never keep a
# file Telegram can't upload anyway (bot upload limit is 2 GB).
MAX_YT_FILESIZE = 2 * 1024 * 1024 * 1024  # 2 GB
YT_SOCKET_TIMEOUT = 30
YT_RETRIES = 3

song_dl = "yt-dlp --force-ipv4 --write-thumbnail --add-metadata --embed-thumbnail -o './temp/%(title)s.%(ext)s' --extract-audio --audio-format mp3 --audio-quality {QUALITY} {video_link}"

thumb_dl = "yt-dlp --force-ipv4 -o './temp/%(title)s.%(ext)s' --write-thumbnail --skip-download {video_link}"
video_dl = "yt-dlp --force-ipv4 --write-thumbnail --add-metadata --embed-thumbnail -o './temp/%(title)s.%(ext)s' -f 'best[height<=480]' {video_link}"
name_dl = (
    "yt-dlp --force-ipv4 --get-filename -o './temp/%(title)s.%(ext)s' {video_link}"
)


def _fmt_duration(seconds):
    """Seconds -> H:MM:SS (or M:SS), the shape the old search results used."""
    seconds = int(seconds or 0)
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _fmt_views(count):
    """1234567 -> 1.2M (the short view-count the old search results used)."""
    try:
        count = int(count or 0)
    except (TypeError, ValueError):
        return "0"
    for suffix, divisor in (("B", 1_000_000_000), ("M", 1_000_000), ("K", 1_000)):
        if count >= divisor:
            text = f"{count / divisor:.1f}".rstrip("0").rstrip(".")
            return f"{text}{suffix}"
    return str(count)


@pool.run_in_thread
def yt_search_entries(query, limit=10):
    """Search YouTube via yt-dlp (``ytsearch:``) and return the results in
    the youtube-search-python shape the rest of the code expects.

    youtube-search-python 1.6.x is incompatible with the installed httpx
    0.29 (it passes the removed ``proxies=`` kwarg), so every search path
    that used ``VideosSearch`` crashed with ``TypeError``. yt-dlp is already
    a pinned dependency and its search works through the same proxy setup
    (``nocheckcertificate``) the download helpers already use.
    """
    query = (query or "").strip()
    if not query:
        return []
    opts = {
        "quiet": True,
        "noplaylist": True,
        "nocheckcertificate": True,
        "extract_flat": True,
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"ytsearch{int(limit)}:{query}", download=False)
    entries = []
    for entry in info.get("entries") or []:
        if not entry or not entry.get("id"):
            continue
        vid = entry["id"]
        desc = (entry.get("description") or "").strip()
        duration = _fmt_duration(entry.get("duration"))
        entries.append(
            {
                "id": vid,
                "title": entry.get("title") or "",
                "link": f"https://www.youtube.com/watch?v={vid}",
                "descriptionSnippet": [{"text": desc}] if desc else [],
                "duration": duration,
                "viewCount": {"short": _fmt_views(entry.get("view_count"))},
                "accessibility": {
                    "title": entry.get("title") or "",
                    "duration": duration,
                },
                "publishedTime": entry.get("upload_date") or "",
                "channel": {
                    "name": entry.get("uploader") or entry.get("channel") or "",
                    "link": entry.get("uploader_url")
                    or entry.get("channel_url")
                    or "",
                },
            }
        )
    return entries


async def yt_search(zed):
    try:
        entries = await yt_search_entries(zed, limit=1)
        if entries:
            return entries[0]["link"]
        return "Couldnt fetch results"
    except Exception:
        return "Couldnt fetch results"


@pool.run_in_thread
def social_download(url, audio_only=False, workdir=None):
    """Download a video/audio/photo URL with yt-dlp (any supported site:
    YouTube, Instagram, TikTok, Facebook, X/Twitter, Threads, Snapchat,
    Pinterest, SoundCloud, Likee and any other yt-dlp extractor).

    Runs in a thread (yt-dlp is blocking). Returns ``(files, info, error)``:
    ``files`` is the list of downloaded file paths (empty on failure),
    ``info`` the yt-dlp info dict (or None), ``error`` a short message
    (or None). The caller owns ``workdir`` and must clean it up.
    """
    url = (url or "").strip()
    if not url:
        return [], None, "لا يوجد رابط"
    workdir = workdir or os.path.join(Config.TMP_DOWNLOAD_DIRECTORY, "social_dl")
    os.makedirs(workdir, exist_ok=True)
    opts = {
        "noplaylist": True,
        "nocheckcertificate": True,
        "quiet": True,
        "no_warnings": True,
        "retries": 2,
        "outtmpl": os.path.join(workdir, "%(title)s.%(ext)s"),
    }
    if audio_only:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}
        ]
    else:
        opts["format"] = "bv*[vcodec^=avc1][height<=720][ext=mp4]+ba[ext=m4a]/b[vcodec^=avc1][height<=720][ext=mp4]/b[height<=720][ext=mp4]/b"
        opts["merge_output_format"] = "mp4"
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception as e:  # noqa: BLE001 - surface any yt-dlp failure as text
        return [], None, str(e)[:300]
    files = sorted(
        f
        for f in os.listdir(workdir)
        if os.path.isfile(os.path.join(workdir, f)) and not f.endswith(".part")
    )
    files = [os.path.join(workdir, f) for f in files]
    if not files:
        return [], info, "لم يتم تنزيل أي ملف — قد يكون الرابط خاصاً أو غير مدعوم"
    return files, info, None


async def ytsearch(query, limit):
    result = ""
    for v in await yt_search_entries(query, limit=limit):
        textresult = f"[{v['title']}](https://www.youtube.com/watch?v={v['id']})\n"
        try:
            textresult += f"**- الوصـف : **`{v['descriptionSnippet'][-1]['text']}`\n"
        except Exception:
            textresult += "**- الوصـف : **`None`\n"
        textresult += f"**- المـده : **{v['duration']}  **- المشـاهـدات : **{v['viewCount']['short']}\n"
        result += f"☞ {textresult}\n"
    return result



class YT_Search_X:
    def __init__(self):
        if not os.path.exists(PATH):
            with open(PATH, "w") as f_x:
                ujson.dump({}, f_x)
        with open(PATH) as yt_db:
            self.db = ujson.load(yt_db)

    def store_(self, rnd_id: str, results: dict):
        self.db[rnd_id] = results
        self.save()

    def save(self):
        with open(PATH, "w") as outfile:
            ujson.dump(self.db, outfile, indent=4)


ytsearch_data = YT_Search_X()

"""
async def yt_data(Mido):
    params = {"format": "json", "url": Mido}
    url = "https://www.youtube.com/oembed"  # https://stackoverflow.com/questions/29069444/returning-the-urls-as-a-list-from-a-youtube-search-query
    query_string = urllib.parse.urlencode(params)
    url = f"{url}?{query_string}"
    with urllib.request.urlopen(url) as response:
        response_text = response.read()
        data = ujson.loads(response_text.decode())
    return data
"""


async def get_ytthumb(videoid: str):
    thumb_quality = [
        "maxresdefault.jpg",  # Best quality
        "hqdefault.jpg",
        "sddefault.jpg",
        "mqdefault.jpg",
        "default.jpg",  # Worst quality
    ]
    thumb_link = "https://i.imgur.com/4LwPLai.png"
    for qualiy in thumb_quality:
        link = f"https://i.ytimg.com/vi/{videoid}/{qualiy}"
        if await AioHttp().get_status(link) == 200:
            thumb_link = link
            break
    return thumb_link


def get_yt_video_id(url: str):
    if match := YOUTUBE_REGEX.search(url):
        return match.group(1)


# Based on https://gist.github.com/AgentOak/34d47c65b1d28829bb17c24c04a0096f
def get_choice_by_id(choice_id, media_type: str):
    if choice_id == "mkv":
        # default format selection
        choice_str = "bestvideo+bestaudio/best"
        disp_str = "best(video+audio)"
    elif choice_id == "mp3":
        choice_str = "320"
        disp_str = "320 Kbps"
    elif choice_id == "mp4":
        # mp4 with H.264 (avc1) only, capped at 720p — Telegram plays H.264
        # mp4 inline as a video; webm/AV1 arrive as a file or won't play.
        choice_str = "bv*[vcodec^=avc1][height<=720][ext=mp4]+ba[ext=m4a]/b[vcodec^=avc1][height<=720][ext=mp4]/b[height<=720][ext=mp4]/b"
        disp_str = "best(video+audio)[mp4]"
    else:
        disp_str = str(choice_id)
        choice_str = (
            f"{disp_str}+(258/256/140/bestaudio[ext=m4a])/best"
            if media_type == "v"
            else disp_str
        )

    return choice_str, disp_str


async def result_formatter(results: list):
    output = {}
    for index, r in enumerate(results, start=1):
        v_deo_id = r.get("id")
        thumb = await get_ytthumb(v_deo_id)
        upld = r.get("channel")
        title = f'<a href={r.get("link")}><b>{r.get("title")}</b></a>\n'
        out = title
        if r.get("descriptionSnippet"):
            out += "<code>{}</code>\n\n".format(
                "".join(x.get("text") for x in r.get("descriptionSnippet"))
            )
        out += f'<b>❯  المـده :</b> {r.get("accessibility").get("duration")}\n'
        views = f'<b>❯  المشـاهـدات :</b> {r.get("viewCount").get("short")}\n'
        out += views
        out += f'<b>❯  تاريـخ الرفـع :</b> {r.get("publishedTime")}\n'
        if upld:
            out += "<b>❯  القنـاة :</b> "
            out += f'<a href={upld.get("link")}>{upld.get("name")}</a>'

        output[index] = dict(
            message=out,
            thumb=thumb,
            video_id=v_deo_id,
            list_view=f'<img src={thumb}><b><a href={r.get("link")}>{index}. {r.get("accessibility").get("title")}</a></b><br>',
        )

    return output


def yt_search_btns(
    data_key: str, page: int, vid: str, total: int, del_back: bool = False
):
    buttons = [
        [
            Button.inline(
                text="رجـوع ⬅️",
                data=f"ytdl_back_{data_key}_{page}",
            ),
            Button.inline(
                text=f"{page} / {total}",
                data=f"ytdl_next_{data_key}_{page}",
            ),
        ],
        [
            Button.inline(
                text="عرض الكل 📜",
                data=f"ytdl_listall_{data_key}_{page}",
            ),
            Button.inline(
                text="⬇️ تحميـل",
                data=f"ytdl_download_{vid}_0",
            ),
        ],
    ]
    if del_back:
        buttons[0].pop(0)
    return buttons


@pool.run_in_thread
def download_button(vid: str, body: bool = False):  # sourcery no-metrics
    # sourcery skip: low-code-quality
    try:
        vid_data = yt_dlp.YoutubeDL(
            {"no-playlist": True, "nocheckcertificate": True}
        ).extract_info(BASE_YT_URL + vid, download=False)
    except ExtractorError:
        vid_data = {"formats": []}
    buttons = [
        [
            Button.inline("⭐️ اعلى دقـه - 📹 MKV", data=f"ytdl_download_{vid}_mkv_v"),
            Button.inline(
                "⭐️ اعلى دقـه - 📹 WebM/MP4",
                data=f"ytdl_download_{vid}_mp4_v",
            ),
        ]
    ]
    # ------------------------------------------------ #
    qual_dict = defaultdict(lambda: defaultdict(int))
    qual_list = ["144p", "240p", "360p", "480p", "720p", "1080p", "1440p"]
    audio_dict = {}
    # ------------------------------------------------ #
    for video in vid_data["formats"]:
        if video.get("filesize"):
            fr_note = video.get("format_note")
            fr_id = int(video.get("format_id"))
            fr_size = video.get("filesize")
            if video.get("ext") == "mp4":
                for frmt_ in qual_list:
                    if fr_note in (frmt_, f"{frmt_}60"):
                        qual_dict[frmt_][fr_id] = fr_size
            if video.get("acodec") != "none":
                bitrrate = int(video.get("abr", 0))
                if bitrrate != 0:
                    audio_dict[
                        bitrrate
                    ] = f"🎵 {bitrrate}Kbps ({humanbytes(fr_size) or 'N/A'})"

    video_btns = []
    for frmt in qual_list:
        frmt_dict = qual_dict[frmt]
        if len(frmt_dict) != 0:
            frmt_id = sorted(list(frmt_dict))[-1]
            frmt_size = humanbytes(frmt_dict.get(frmt_id)) or "N/A"
            video_btns.append(
                Button.inline(
                    f"📹 {frmt} ({frmt_size})",
                    data=f"ytdl_download_{vid}_{frmt_id}_v",
                )
            )
    buttons += sublists(video_btns, width=2)
    buttons += [
        [Button.inline("⭐️ اعلى دقـه - 🎵 320Kbps - MP3", data=f"ytdl_download_{vid}_mp3_a")]
    ]
    buttons += sublists(
        [
            Button.inline(audio_dict.get(key_), data=f"ytdl_download_{vid}_{key_}_a")
            for key_ in sorted(audio_dict.keys())
        ],
        width=2,
    )
    if body:
        vid_body = f"<a href={vid_data.get('webpage_url')}><b>[{vid_data.get('title')}]</b></a>"
        return vid_body, buttons
    return buttons


def _download_error_message(exc):
    """User-facing message for a failed download (callers show str(retcode)).

    A size-limit failure gets a clear Arabic message instead of yt-dlp's
    English "File is larger than max-filesize" text.
    """
    text = str(exc or "")
    if "max-filesize" in text or "larger than" in text:
        return "**⌔╎الملف أكبر من الحد المسموح (2GB) — جرّب جودة أخف**"
    return text or "**⌔╎تعذّر تحميل المقطع — حاول مجدداً**"


@pool.run_in_thread
def _tubeDl(url: str, starttime, uid: str):
    ydl_opts = {
        "addmetadata": True,
        "geo_bypass": True,
        "nocheckcertificate": True,
        "noplaylist": True,
        "socket_timeout": YT_SOCKET_TIMEOUT,
        "retries": YT_RETRIES,
        "fragment_retries": YT_RETRIES,
        "max_filesize": MAX_YT_FILESIZE,
        "outtmpl": os.path.join(
            Config.TEMP_DIR, str(starttime), "%(title)s-%(format)s.%(ext)s"
        ),
        #         "logger": LOGS,
        "format": uid,
        "merge_output_format": "mp4",
        # node is installed on the host: yt-dlp needs a JS runtime to
        # decipher signatures, otherwise formats randomly go missing and
        # downloads fail with "Requested format is not available".
        "js_runtimes": ["node"],
        "writethumbnail": True,
        "prefer_ffmpeg": True,
        "postprocessors": [
            {"key": "FFmpegMetadata"}
            # ERROR R15: Memory quota vastly exceeded
            # {"key": "FFmpegVideoConvertor", "preferedformat": "mp4"},
        ],
        "quiet": True,
    }
    tmpdir = os.path.join(Config.TEMP_DIR, str(starttime))
    # The caller needs the downloaded files on success, so the temp dir is
    # only removed when the download fails (finally + success flag).
    downloaded = False
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            x = ydl.download([url])
        downloaded = True
    except DownloadError as e:
        LOGS.error(e)
        return _download_error_message(e)
    except GeoRestrictedError:
        LOGS.error("هذا الفيديو غير متاح  في بلدك")
        return "**⌔╎هذا الفيديو غير متاح في بلدك**"
    finally:
        if not downloaded:
            shutil.rmtree(tmpdir, ignore_errors=True)
    return x


@pool.run_in_thread
def _mp3Dl(url: str, starttime, uid: str):
    _opts = {
        "outtmpl": os.path.join(Config.TEMP_DIR, str(starttime), "%(title)s.%(ext)s"),
        #         "logger": LOGS,
        "writethumbnail": True,
        "prefer_ffmpeg": True,
        "format": "bestaudio/best",
        "geo_bypass": True,
        "nocheckcertificate": True,
        "noplaylist": True,
        # node is installed on the host: yt-dlp needs a JS runtime to
        # decipher signatures, otherwise formats randomly go missing.
        "js_runtimes": ["node"],
        "socket_timeout": YT_SOCKET_TIMEOUT,
        "retries": YT_RETRIES,
        "fragment_retries": YT_RETRIES,
        "max_filesize": MAX_YT_FILESIZE,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": uid,
            },
            {"key": "EmbedThumbnail"},  # ERROR: Conversion failed!
            {"key": "FFmpegMetadata"},
        ],
        "quiet": True,
    }
    tmpdir = os.path.join(Config.TEMP_DIR, str(starttime))
    # The caller needs the downloaded files on success, so the temp dir is
    # only removed when the download fails (finally + success flag).
    downloaded = False
    try:
        with yt_dlp.YoutubeDL(_opts) as ytdl:
            dloader = ytdl.download([url])
        downloaded = True
    except Exception as y_e:
        LOGS.exception(y_e)
        return _download_error_message(y_e)
    finally:
        if not downloaded:
            shutil.rmtree(tmpdir, ignore_errors=True)
    return dloader
