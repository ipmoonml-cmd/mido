# Mido - Mido
# Copyright (C) 2023 Mido . All Rights Reserved
#
# أوامر التحميل من جميع المنصات عبر yt-dlp + أوامر بحث تيليجرام.
# (انستا / فيس / تويتر / بنترست / سناب / ساوند / ثريدز / لايكي / تحميل عام)

import os
import re
import shutil

from telethon.tl.functions.contacts import SearchRequest
from telethon.tl.functions.stories import (
    GetPeerStoriesRequest,
    GetStoriesByIDRequest,
)

from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..helpers.functions.utube import social_download
from ..helpers.utils import reply_id
from ..helpers.utils.http import aget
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


async def _download_and_send(event, url, audio_only=False, caption_prefix=""):
    """Download ``url`` with yt-dlp and send the file(s) to the chat."""
    status = await edit_or_reply(event, "**╮ ❐ جـارِ التحميـل ...𓅫╰**")
    workdir = os.path.join(
        Config.TMP_DOWNLOAD_DIRECTORY, "social_dl", str(event.id)
    )
    try:
        files, info, error = await social_download(
            url, audio_only=audio_only, workdir=workdir
        )
        if error or not files:
            return await status.edit(
                f"**- عذراً .. فشل التحميل ؟!**\n`{error or 'لا يوجد ملف'}`"
            )
        title = ((info or {}).get("title") or "").strip()
        caption = f"**{caption_prefix}{title}**" if title else caption_prefix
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


def _dl_cmd(name, usage, header):
    """Decorator factory for the one-line platform download commands."""

    def decorator(func):
        return zedub.zed_cmd(
            pattern=rf"{name}(?:\s|$)([\s\S]*)",
            command=(name, plugin_category),
            info={
                "header": header,
                "الاستخـدام": usage,
                "مثــال": f"{{tr}}{name} + رابط",
            },
        )(func)

    return decorator


@_dl_cmd("انستا", "{tr}انستا + رابط", "لـ تحميـل الصـور ومقـاطع الفيديـو مـن الانستجـرام")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط انستجـرام للتحميـل ..**\n`.انستا + الرابط`"
        )
    await _download_and_send(event, url, caption_prefix="⎉╎انستجـرام 📷\n")


@_dl_cmd("فيس", "{tr}فيس + رابط", "لـ تحميـل مقـاطع الفيديـو مـن فيس بـوك")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط فيس بـوك للتحميـل ..**\n`.فيس + الرابط`"
        )
    await _download_and_send(event, url, caption_prefix="⎉╎فيس بـوك 👤\n")


@_dl_cmd("تويتر", "{tr}تويتر + رابط", "لـ تحميـل مقـاطع الفيديـو مـن تويتـر 𝕏")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط تويتـر للتحميـل ..**\n`.تويتر + الرابط`"
        )
    await _download_and_send(event, url, caption_prefix="⎉╎تويتـر 𝕏 ✖️\n")


@_dl_cmd("بنترست", "{tr}بنترست + رابط", "لـ تحميـل الصـور ومقـاطع الفيديـو مـن بنتـرست")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط بنتـرست للتحميـل ..**\n`.بنترست + الرابط`"
        )
    await _download_and_send(event, url, caption_prefix="⎉╎بنتـرست 📍\n")


@_dl_cmd("سناب", "{tr}سناب + رابط", "لـ تحميـل مقـاطع الفيديـو مـن سنـاب شـات")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط سنـاب شـات للتحميـل ..**\n`.سناب + الرابط`"
        )
    await _download_and_send(event, url, caption_prefix="⎉╎سنـاب شـات 👻\n")


@_dl_cmd("ساوند", "{tr}ساوند + رابط", "لـ تحميـل الاغـاني مـن سـاونـد كلـود")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط سـاونـد كلـود للتحميـل ..**\n`.ساوند + الرابط`"
        )
    await _download_and_send(
        event, url, audio_only=True, caption_prefix="⎉╎سـاونـد كلـود 🎵\n"
    )


@_dl_cmd("ثريدز", "{tr}ثريدز + رابط", "لـ تحميـل مقـاطع الفيديـو مـن ثـريـدز")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط ثـريـدز للتحميـل ..**\n`.ثريدز + الرابط`"
        )
    await _download_and_send(event, url, caption_prefix="⎉╎ثـريـدز 💬\n")


@_dl_cmd("لايكي", "{tr}لايكي + رابط", "لـ تحميـل مقـاطع الفيديـو مـن لايكـي")
async def _(event):
    url = await _find_url(event, event.pattern_match.group(1))
    if not url:
        return await edit_delete(
            event, "**- ارسـل رابـط لايكـي للتحميـل ..**\n`.لايكي + الرابط`"
        )
    await _download_and_send(event, url, caption_prefix="⎉╎لايكـي 🎬\n")


@zedub.zed_cmd(
    pattern=r"تحميل(?:\s|$)([\s\S]*)",
    command=("تحميل", plugin_category),
    info={
        "header": "لـ تحميـل فيديـو او صـوت او صـوره مـن أي منصـه برابـط",
        "الاستخـدام": "{tr}تحميل + رابط",
        "مثــال": "{tr}تحميل https://...",
    },
)
async def _(event):
    arg = (event.pattern_match.group(1) or "").strip()
    # `.تحميل صوت` / `.تحميل فيديو` belong to the YouTube plugin.
    if arg.startswith(("صوت", "فيديو")):
        return
    url = await _find_url(event, arg)
    if not url:
        return await edit_delete(
            event,
            "**- ارسـل رابـط للتحميـل ..**\n`.تحميل + الرابط`\n**- يدعـم يوتيـوب وانستجـرام وتيـك تـوك وفيـس بـوك وتويتـر وثـريـدز وسنـاب وبنتـرست وسـاونـد كلـود وغيرهـا**",
        )
    await _download_and_send(event, url, caption_prefix="⎉╎تم التحميـل 🌐\n")


@zedub.zed_cmd(
    pattern=r"تلي(?:\s|$)([\s\S]*)",
    command=("تلي", plugin_category),
    info={
        "header": "لـ البحـث عـن قنـوات + مجموعـات داخـل تيليجـرام بالكلمـه",
        "الاستخـدام": "{tr}تلي + كلمة",
        "مثــال": "{tr}تلي افلام",
    },
)
async def _(event):
    query = (event.pattern_match.group(1) or "").strip()
    if not query:
        return await edit_delete(
            event, "**- اكتـب كلمـه للبحـث عـن قنـوات ومجموعـات ..**\n`.تلي + الكلمة`"
        )
    status = await edit_or_reply(event, "**╮ ❐ جـارِ البحث عن قنوات ومجموعات ...𓅫╰**")
    try:
        found = await event.client(SearchRequest(q=query, limit=10))
    except Exception as e:  # noqa: BLE001
        return await status.edit(f"**- فشـل البحـث ؟!**\n`{e}`")
    lines = [f"ᯓ Mido 𝗨𝘀𝗲𝗿𝗯𝗼𝘁 - نتائـج البحـث عـن `{query}` 🔎"]
    for chat in found.chats or []:
        title = getattr(chat, "title", "") or ""
        username = getattr(chat, "username", None)
        count = getattr(chat, "participants_count", None)
        link = f"https://t.me/{username}" if username else ""
        kind = "قنـاة" if getattr(chat, "broadcast", False) else "مجموعـة"
        extra = f" • {count} عضـو" if count else ""
        lines.append(f"\n**• {kind} :** {title}{extra}\n{link}" if link else f"\n**• {kind} :** {title}{extra}")
    for user in found.users or []:
        name = (getattr(user, "first_name", "") or "") + (
            f" {user.last_name}" if getattr(user, "last_name", None) else ""
        )
        username = getattr(user, "username", None)
        if username:
            lines.append(f"\n**• مستخـدم :** {name.strip()}\nhttps://t.me/{username}")
    if len(lines) == 1:
        return await status.edit(f"**- لا توجـد نتائـج عـن `{query}` ؟!**")
    await status.edit("\n".join(lines), link_preview=False)


@zedub.zed_cmd(
    pattern=r"كلمه(?:\s|$)([\s\S]*)",
    command=("كلمه", plugin_category),
    info={
        "header": "لـ البحـث عـن كلمـه محـدده داخـل المجموعـة",
        "الاستخـدام": "{tr}كلمه + الكلمة (داخل المجموعة)",
        "مثــال": "{tr}كلمه افلام",
    },
)
async def _(event):
    word = (event.pattern_match.group(1) or "").strip()
    if not word:
        return await edit_delete(
            event, "**- اكتـب الكلمـه للبحـث عنهـا داخـل المجموعـة ..**\n`.كلمه + الكلمة`"
        )
    if not event.is_group:
        return await edit_delete(
            event, "**- هـذا الامـر يعمـل داخـل المجموعـات فقـط ..**"
        )
    status = await edit_or_reply(event, f"**╮ ❐ جـارِ البحث عـن `{word}` داخـل المجموعـة ...𓅫╰**")
    try:
        messages = [
            m
            async for m in event.client.iter_messages(
                event.chat_id, search=word, limit=10
            )
        ]
    except Exception as e:  # noqa: BLE001
        return await status.edit(f"**- فشـل البحـث ؟!**\n`{e}`")
    if not messages:
        return await status.edit(f"**- لا توجـد رسائـل تحتوـي عـلى `{word}` ؟!**")
    chat = await event.get_chat()
    username = getattr(chat, "username", None)
    if username:
        base = f"https://t.me/{username}"
    else:
        base = f"https://t.me/c/{str(event.chat_id)[4:]}"
    lines = [f"ᯓ Mido 𝗨𝘀𝗲𝗿𝗯𝗼𝘁 - نتائـج البحـث عـن `{word}` 🔎"]
    for msg in messages:
        sender = ""
        try:
            sender_obj = await msg.get_sender()
            sender = getattr(sender_obj, "first_name", "") or ""
        except Exception:  # noqa: BLE001
            sender = ""
        text = (msg.text or "").replace("\n", " ")[:60]
        lines.append(f"\n**• [{sender or 'رسالة'}]({base}/{msg.id})**\n{text}")
    await status.edit("\n".join(lines), link_preview=False)


@zedub.zed_cmd(
    pattern=r"ستوري(?:\s|$)([\s\S]*)",
    command=("ستوري", plugin_category),
    info={
        "header": "لـ تحميـل ستـوريـات تيليجـرام",
        "الاستخـدام": "{tr}ستوري + معرف الشخص او رابط الستوري",
        "مثــال": "{tr}ستوري @username",
    },
)
async def _(event):
    arg = (event.pattern_match.group(1) or "").strip()
    if not arg:
        return await edit_delete(
            event,
            "**- ارسـل معـرف الشخـص او رابـط الستـوري ..**\n`.ستوري @username`\n`.ستوري https://t.me/username/s/123`",
        )
    status = await edit_or_reply(event, "**╮ ❐ جـارِ جلـب الستـوري ...𓅫╰**")
    story_id = None
    index = 0
    match = re.search(r"t\.me/([\w_]+)/s/(\d+)", arg)
    if match:
        username, story_id = match.group(1), int(match.group(2))
    else:
        parts = arg.split()
        username = parts[0].lstrip("@")
        if len(parts) > 1 and parts[1].isdigit():
            index = int(parts[1]) - 1
    try:
        peer = await event.client.get_input_entity(username)
        if story_id is not None:
            result = await event.client(GetStoriesByIDRequest(peer, [story_id]))
        else:
            result = await event.client(GetPeerStoriesRequest(peer))
        stories = result.stories or []
    except Exception as e:  # noqa: BLE001
        return await status.edit(f"**- تعـذر جلـب الستـوري ؟!**\n`{e}`")
    if not stories:
        return await status.edit("**- لا توجـد ستـوريـات متاحـه لهـذا الحسـاب ؟!**")
    if index < 0 or index >= len(stories):
        index = 0
    story = stories[index]
    if not getattr(story, "media", None):
        return await status.edit("**- هـذه الستـوري بـدون ميديـا ؟!**")
    workdir = os.path.join(
        Config.TMP_DOWNLOAD_DIRECTORY, "stories", str(event.id)
    )
    os.makedirs(workdir, exist_ok=True)
    try:
        path = await event.client.download_media(story.media, file=workdir)
        if not path:
            return await status.edit("**- تعـذر تحميـل الستـوري ؟!**")
        caption = f"**⎉╎ستـوري @{username} ✈️**"
        if getattr(story, "caption", None):
            caption += f"\n{story.caption}"
        await event.client.send_file(
            event.chat_id, path, caption=caption, reply_to=await reply_id(event)
        )
        await status.delete()
    except Exception as e:  # noqa: BLE001
        await status.edit(f"**- حدث خطأ أثناء تحميل الستوري ؟!**\n`{e}`")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@zedub.zed_cmd(
    pattern=r"كيثاب(?:\s|$)([\s\S]*)",
    command=("كيثاب", plugin_category),
    info={
        "header": "لـ تحميـل مستـودع مـن كيثـاب Github كملـف مضغـوط",
        "الاستخـدام": "{tr}كيثاب + اسم المستخدم/اسم المستودع",
        "مثــال": "{tr}كيثاب torvalds/linux",
    },
)
async def _(event):
    arg = (event.pattern_match.group(1) or "").strip()
    arg = re.sub(r"^https?://github\.com/", "", arg).strip("/")
    parts = arg.split()
    if not parts or "/" not in parts[0]:
        return await edit_delete(
            event,
            "**- اكتـب اسـم المستـودع ..**\n`.كيثاب اسم المستخدم/اسم المستودع`\n`.كيثاب torvalds/linux`",
        )
    repo = parts[0]
    branch = parts[1] if len(parts) > 1 else None
    user, name = repo.split("/", 1)
    status = await edit_or_reply(
        event, f"**╮ ❐ جـارِ التحميـل مـن كيثـاب `{repo}` ...♥️╰**"
    )
    data = None
    used_branch = None
    for candidate in [branch] if branch else ["main", "master"]:
        url = (
            f"https://codeload.github.com/{user}/{name}"
            f"/zip/refs/heads/{candidate}"
        )
        try:
            resp = await aget(url)
        except Exception:  # noqa: BLE001
            continue
        if resp.status_code == 200 and resp.content:
            data = resp.content
            used_branch = candidate
            break
    if data is None:
        return await status.edit(
            f"**⎉╎عـذراً .. لـم استطـع ايجـاد المستـودع `{repo}`**"
        )
    workdir = os.path.join(
        Config.TMP_DOWNLOAD_DIRECTORY, "github", str(event.id)
    )
    os.makedirs(workdir, exist_ok=True)
    try:
        path = os.path.join(workdir, f"{name}-{used_branch}.zip")
        with open(path, "wb") as file:
            file.write(data)
        await event.client.send_file(
            event.chat_id,
            path,
            caption=f"**⎉╎الريبـو :- `{repo}`**\n**⎉╎الفـرع :- `{used_branch}`**\n**⎉╎تم التحميـل .. بنجـاح ✅**",
            reply_to=await reply_id(event),
        )
        await status.delete()
    except Exception as e:  # noqa: BLE001
        await status.edit(f"**- حدث خطأ أثناء التحميل ؟!**\n`{e}`")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
