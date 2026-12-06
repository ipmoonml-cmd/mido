import asyncio
from pathlib import Path

# Ported 2026-12-02 to py-tgcalls 2.3.3. The original code used the pytgcalls
# 1.x API (StreamType, join_group_call(..., stream_type=...), change_stream,
# pause_stream, resume_stream, on_stream_end, overload_quiet_mode). No
# installable 1.x version exists any more (0.9.x files are gone from PyPI;
# 1.x join_group_call never accepted stream_type anyway), and every 2.x/3.x
# release dropped that API, so the voice helper was ported instead:
#   PyTgCalls(client, overload_quiet_mode=True) -> PyTgCalls(client)
#   join_group_call(chat_id, stream, join_as, stream_type) -> play(chat_id, stream, config=GroupCallConfig(join_as=...))
#   change_stream(chat_id, stream) -> play(chat_id, stream)  (play() switches stream when already in a call)
#   leave_group_call(chat_id) -> leave_call(chat_id)
#   pause_stream / resume_stream -> pause / resume
#   StreamAudioEnded -> StreamEnded with stream_type == Type.AUDIO
#   @app.on_stream_end() -> @app.on_update()
from pytgcalls import PyTgCalls
from pytgcalls.exceptions import NoActiveGroupCall
from pytgcalls.types import GroupCallConfig, MediaStream
from pytgcalls.types.stream import StreamEnded
from telethon import functions
from telethon.errors import ChatAdminRequiredError
from yt_dlp import YoutubeDL

from .stream_helper import Stream, check_url, video_dl, yt_regex
from zira.helpers.utils.http import aget, apost


class ZedVC:
    def __init__(self, client) -> None:
        self.app = PyTgCalls(client)
        self.client = client
        self.CHAT_ID = None
        self.CHAT_NAME = None
        self.PLAYING = False
        self.PAUSED = False
        self.MUTED = False
        self.PLAYLIST = []

    async def start(self):
        await self.app.start()

    def clear_vars(self):
        self.CHAT_ID = None
        self.CHAT_NAME = None
        self.PLAYING = False
        self.PAUSED = False
        self.MUTED = False
        self.PLAYLIST = []

    async def join_vc(self, chat, join_as=None):
        if self.CHAT_ID:
            return f"**- مـوجـود بالفعـل بالمحـادثـه الصـوتيـه عـلى** {self.CHAT_NAME}"
        if join_as:
            try:
                join_as_chat = await self.client.get_entity(int(join_as))
                join_as_title = f" كـ **{join_as_chat.title}**"
            except ValueError:
                return "**- قم باضافة ايدي المجموعه لامر الانضمام**"
        else:
            join_as_chat = await self.client.get_me()
            join_as_title = ""
        try:
            # play() joins the call (and auto-creates it when auto_start is on)
            # and plays silence, so we join without audible audio.
            await self.app.play(
                chat.id,
                MediaStream("zedthon/ahmed/Silence01s.mp3", video_flags=MediaStream.Flags.IGNORE),
                config=GroupCallConfig(join_as=join_as_chat),
            )
        except NoActiveGroupCall:
            try:
                await self.client(
                    functions.phone.CreateGroupCallRequest(
                        peer=chat,
                        title="ZedVC",
                    )
                )
                await self.join_vc(chat=chat, join_as=join_as)
            except ChatAdminRequiredError:
                return "**- انت بحاجـه الى صلاحيـات المشـرف لبـدء محـادثه صـوتيـه, او قم بطلـب من احـد المشـرفين**"
        self.CHAT_ID = chat.id
        self.CHAT_NAME = chat.title
        return f"**- تم الانضمـام بنجـاح الى المحادثـه الصـوتيـه** **{chat.title}**{join_as_title}"

    async def leave_vc(self):
        try:
            await self.app.leave_call(self.CHAT_ID)
        except Exception:
            pass
        self.CHAT_NAME = None
        self.CHAT_ID = None
        self.PLAYING = False
        self.PLAYLIST = []

    async def play_song(self, input, stream=Stream.audio, force=False):
        if yt_regex.match(input):
            with YoutubeDL({"nocheckcertificate": True, "quiet": True}) as ytdl:
                ytdl_data = ytdl.extract_info(input, download=False)
                title = ytdl_data.get("title", None)
            if title:
                playable = await video_dl(input, title)
            else:
                return "**- خطـأ بجلب الرابـط**"
        elif check_url(input):
            try:
                res = await aget(input, allow_redirects=True, stream=True)
                ctype = res.headers.get("Content-Type")
                if "video" not in ctype or "audio" not in ctype:
                    return "- رابـط غيـر صـالح ؟!"
                name = res.headers.get("Content-Disposition", None)
                if name:
                    title = name.split('="')[0].split('"') or ""
                else:
                    title = input
                playable = input
            except Exception as e:
                return f"**- رابـط غيـر صـالح :**\n\n{e}"
        else:
            path = Path(input)
            if path.exists():
                if not path.name.endswith(
                    (".mkv", ".mp4", ".webm", ".m4v", ".mp3", ".flac", ".wav", ".m4a")
                ):
                    return "**- ملف غيـر صـالح لتشغيـله**"
                playable = str(path.absolute())
                title = path.name
            else:
                return "**- مسـار الملـف غيـر موجـود ؟!**"
        print(playable)
        if self.PLAYING and not force:
            self.PLAYLIST.append({"title": title, "path": playable, "stream": stream})
            return f"- تم الاضـافه لـ قـائمـة التشغيـل ✓\n- المـوقـع: {len(self.PLAYLIST)+1}"
        if not self.PLAYING:
            self.PLAYLIST.append({"title": title, "path": playable, "stream": stream})
            await self.skip()
            return f"**- جـارِ تشغيـل** {title}"
        if force and self.PLAYING:
            self.PLAYLIST.insert(
                0, {"title": title, "path": playable, "stream": stream}
            )
            await self.skip()
            return f"**- جـارِ تشغيـل** {title}"

    async def handle_next(self, update):
        if isinstance(update, StreamEnded) and update.stream_type == StreamEnded.Type.AUDIO:
            await self.skip()

    async def skip(self, clear=False):
        if clear:
            self.PLAYLIST = []

        if not self.PLAYLIST:
            if self.PLAYING:
                await self.app.play(
                    self.CHAT_ID,
                    MediaStream("zedthon/ahmed/Silence01s.mp3", video_flags=MediaStream.Flags.IGNORE),
                )
            self.PLAYING = False
            return "**- التخطـي:\nقائمـة الشغيـل فارغـه ؟!**"

        next = self.PLAYLIST.pop(0)
        if next["stream"] == Stream.audio:
            streamable = MediaStream(next["path"], video_flags=MediaStream.Flags.IGNORE)
        else:
            streamable = MediaStream(next["path"])
        try:
            await self.app.play(self.CHAT_ID, streamable)
        except Exception:
            await self.skip()
        self.PLAYING = next
        return f"**- تم التخطي\n- جـارِ تشغيـل :** `{next['title']}`"

    async def pause(self):
        if not self.PLAYING:
            return "**- لايـوجـد شـي لـ الايقـاف ؟!**"
        if not self.PAUSED:
            await self.app.pause(self.CHAT_ID)
            self.PAUSED = True
        return f"**- تم التمهـل في** {self.CHAT_NAME}"

    async def resume(self):
        if not self.PLAYING:
            return "**- لايـوجـد شـي لـ الاستئنـاف ؟!**"
        if self.PAUSED:
            await self.app.resume(self.CHAT_ID)
            self.PAUSED = False
        return f"**- تم الاستئنـاف في**  {self.CHAT_NAME}"

    # async def mute(self):
    #     if not self.PLAYING:
    #         return "Nothing is playing to Mute"
    #     if not self.MUTED:
    #         await self.app.mute(self.CHAT_ID)
    #         self.PAUSED = True
    #     return f"Muted Stream on {self.CHAT_NAME}"

    # async def unmute(self):
    #     if not self.PLAYING:
    #         return "Nothing is playing to Mute"
    #     if not self.MUTED:
    #         await self.app.unmute(self.CHAT_ID)
    #         self.PAUSED = False
    #     return f"Unmuted Stream on {self.CHAT_NAME}"
