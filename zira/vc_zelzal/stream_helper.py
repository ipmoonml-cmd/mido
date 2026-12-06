import re
import os
import enum
from enum import Enum

from urllib.parse import urlparse
from ..utils import runcmd
from yt_dlp import YoutubeDL


class Stream(Enum):
    audio = 1
    video = 2


yt_regex_str = r"^((?:https?:)?\/\/)?((?:www|m)\.)?((?:youtube(-nocookie)?\.com|youtu.be))(\/(?:[\w\-]+\?v=|embed\/|v\/)?)([\w\-]+)(\S+)?$"

yt_regex = re.compile(yt_regex_str)


def check_url(url):
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return False
    return url


async def get_yt_stream_link(url, audio_only=False):
    if audio_only:
        return (
            await runcmd(
                f"yt-dlp --no-warnings --no-check-certificate --geo-bypass -f bestaudio -g {url}"
            )
        )[0]
    return (
        await runcmd(
            f"yt-dlp --no-warnings --no-check-certificate --geo-bypass -f best -g {url}"
        )
    )[0]


async def video_dl(url, title):
    path = f"temp/{title.replace(' ', '_')}.mp4"
    video_opts = {
        "format": "best",
        "addmetadata": True,
        "writethumbnail": False,
        "prefer_ffmpeg": True,
        "geo_bypass": True,
        "nocheckcertificate": True,
        "postprocessors": [
            {"key": "FFmpegVideoConvertor", "preferedformat": "mp4"},
            {"key": "FFmpegMetadata"},
        ],
        "outtmpl": path,
        "logtostderr": False,
        "quiet": True,
    }

    with YoutubeDL(video_opts) as ytdl:
        ytdl.extract_info(url)
    return path
