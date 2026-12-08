# Mido ®
# Ported from ZED (_afk.py).
# Aliases of Mido's .سليب / .سليب_ميديا: .تنبيه (AFK with reason) and .منبه (AFK with media).
# Shares state with Mido's afk.py via lazy import (AFK_ is the same object).

from datetime import datetime

from telethon.tl import functions, types

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.tools import media_type
from . import BOTLOG, BOTLOG_CHATID

plugin_category = "البوت"


@zedub.zed_cmd(
    pattern=r"تنبيه(?:\s|$)([\s\S]*)",
    command=("تنبيه", plugin_category),
    info={
        "header": "لـ تنبيه",
        "الاستخـدام": "{tr}تنبيه <سبب اختياري>",
    },
)
async def _(event):
    from .afk import AFK_

    if event.fwd_from:
        return
    AFK_.USERAFK_ON = {}
    AFK_.afk_time = None
    AFK_.last_afk_message = {}
    AFK_.afk_end = {}
    AFK_.afk_type = "text"
    start_1 = datetime.now()
    AFK_.afk_on = True
    AFK_.afk_star = start_1.replace(microsecond=0)
    if not AFK_.USERAFK_ON:
        input_str = event.pattern_match.group(1)
        if ";" in input_str:
            msg, mlink = input_str.split(";", 1)
            AFK_.reason = f"[{msg.strip()}]({mlink.strip()})"
            AFK_.msg_link = True
        else:
            AFK_.reason = input_str
            AFK_.msg_link = False
        last_seen_status = await event.client(
            functions.account.GetPrivacyRequest(types.InputPrivacyKeyStatusTimestamp())
        )
        if isinstance(last_seen_status.rules, types.PrivacyValueAllowAll):
            AFK_.afk_time = datetime.now()
        AFK_.USERAFK_ON = f"**عـلى :** {AFK_.reason}"
        if AFK_.reason:
            await edit_delete(
                event, f"**╮ سأذهب بعيدًا الـى النـوم 🥱🔕♥️والسبب ~ ╰** {AFK_.reason}", 5
            )
        else:
            await edit_delete(event, "**╮ سأذهب بعيدًا الـى النـوم 🥱🔕♥️╰**", 5)
        if BOTLOG:
            if AFK_.reason:
                await event.client.send_message(
                    BOTLOG_CHATID,
                    f"#تفعيل_التنبيه \n**╮ تـم تفعيـل التنبيـه 🔊╰، والسبب هـو {AFK_.reason} **",
                )
            else:
                await event.client.send_message(
                    BOTLOG_CHATID,
                    "#تفعيل_التنبيه \n **تـم تفعيـل التنبيـه ، مـع عـدم ذكر السبب**",
                )


@zedub.zed_cmd(
    pattern=r"منبه(?:\s|$)([\s\S]*)",
    command=("منبه", plugin_category),
    info={
        "header": "لـ منبه",
        "الاستخـدام": "{tr}منبه <سبب اختياري> (بالرد على ميديا)",
    },
)
async def _(event):
    from .afk import AFK_

    if event.fwd_from:
        return
    reply = await event.get_reply_message()
    media_t = media_type(reply)
    if media_t == "Sticker" or not media_t:
        return await edit_or_reply(
            event, "**╮ بالـرد ﮼؏ الميـديا لتفعيل تنبيـه الوسائـط 🔊╰**"
        )
    if not BOTLOG:
        return await edit_or_reply(
            event, "** لاستخدام منبـه الوسائـط تحتاج إلى ضبط فـار  PRIVATE_GROUP_BOT_API_ID config**"
        )
    AFK_.USERAFK_ON = {}
    AFK_.afk_time = None
    AFK_.last_afk_message = {}
    AFK_.afk_end = {}
    AFK_.media_afk = None
    AFK_.afk_type = "media"
    start_1 = datetime.now()
    AFK_.afk_on = True
    AFK_.afk_star = start_1.replace(microsecond=0)
    if not AFK_.USERAFK_ON:
        input_str = event.pattern_match.group(1)
        AFK_.reason = input_str
        last_seen_status = await event.client(
            functions.account.GetPrivacyRequest(types.InputPrivacyKeyStatusTimestamp())
        )
        if isinstance(last_seen_status.rules, types.PrivacyValueAllowAll):
            AFK_.afk_time = datetime.now()
        AFK_.USERAFK_ON = f"**عـلى :** {AFK_.reason}"
        if AFK_.reason:
            await edit_delete(
                event, f"**╮ سأذهب بعيدًا الـى النـوم 🥱🔕♥️والسبب ~ ╰** {AFK_.reason}", 5
            )
        else:
            await edit_delete(event, "**╮ سأذهب بعيدًا الـى النـوم 🥱🔕♥️╰**", 5)
        AFK_.media_afk = await reply.forward_to(BOTLOG_CHATID)
        if AFK_.reason:
            await event.client.send_message(
                BOTLOG_CHATID,
                f"#تفعيل_التنبيه \n**╮ تـم تفعيـل التنبيـه 🔊╰، والسبب هـو {AFK_.reason} **",
            )
        else:
            await event.client.send_message(
                BOTLOG_CHATID,
                "#تفعيل_التنبيه \n **تـم تفعيـل التنبيـه ، مـع عـدم ذكر السبب**",
            )
