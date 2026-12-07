# Mido ®
# Ported from Zed-Thon (ترجمه.py) — googletrans replaced with Mido's
# deep-translator based getTranslate helper (googletrans is not installed).
# Commands: .ترجمه | .trt | .lang trt

from deep_translator import GoogleTranslator

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.functions import getTranslate
from ..helpers.functions.utils import deEmojify
from . import BOTLOG, BOTLOG_CHATID, zedub

# {code: name} — same construction Mido's scanner plugin uses.
LANGUAGES = {
    code: name
    for name, code in GoogleTranslator(source="auto", target="en")
    .get_supported_languages(as_dict=True)
    .items()
}

plugin_category = "الادوات"

TRT_LANG = "en"


@zedub.zed_cmd(
    pattern=r"ترجمه (.*)",
    command=("ترجمه", plugin_category),
    info={
        "header": "لـ ترجمـة النـص الى لغـة اخـرى",
        "الاستخـدام": "{tr}ترجمه ar/en بالـرد ع الرسالـة او {tr}ترجمه en;النـص",
    },
)
async def _(event):
    if event.fwd_from:
        return
    input_str = event.pattern_match.group(1)
    if event.reply_to_msg_id:
        previous_message = await event.get_reply_message()
        text = previous_message.message
        lan = input_str or "en"
    elif ";" in input_str:
        lan, text = input_str.split(";", 1)
    else:
        await edit_delete(
            event, "⪼ **للترجمه رد على الرساله واكتب .ترجمه مع كود الدوله**", time=5
        )
        return
    text = deEmojify(text.strip())
    lan = lan.strip()
    if lan not in LANGUAGES:
        await edit_delete(event, f"⪼ **كود لغه غير صحيح :** `{lan}`", time=5)
        return
    try:
        translated = await getTranslate(text, dest=lan)
        after_tr_text = translated.text
        src_name = LANGUAGES.get(translated.src, translated.src)
        output_str = (
            f"⪼ **تمت الترجمه من ↫ {src_name} الى {LANGUAGES[lan]} :**\n\n{after_tr_text}"
        )
        await edit_or_reply(event, output_str)
    except Exception as exc:
        await edit_delete(event, str(exc), time=5)


@zedub.zed_cmd(
    pattern=r"trt(?: |$)([\s\S]*)",
    command=("trt", plugin_category),
    info={
        "header": "لـ ترجمـة النـص الى اللغـة الافتراضيـة",
        "الاستخـدام": "{tr}trt بالـرد ع الرسالـة او مع النـص",
    },
)
async def translateme(trans):
    textx = await trans.get_reply_message()
    message = trans.pattern_match.group(1)
    if message:
        pass
    elif textx:
        message = textx.text
    else:
        await edit_or_reply(trans, "`Give a text or reply to a message to translate!`")
        return
    try:
        reply_text = await getTranslate(deEmojify(message), dest=TRT_LANG)
    except ValueError:
        await edit_delete(trans, "`Invalid destination language.`", time=5)
        return
    source_lan = LANGUAGES.get(reply_text.src.lower(), reply_text.src)
    transl_lan = LANGUAGES.get(reply_text.dest.lower(), reply_text.dest)
    reply_text = (
        f"**From {source_lan}({reply_text.src.lower()}) "
        f"to {transl_lan}({reply_text.dest.lower()}) :**\n`{reply_text.text}`"
    )
    await edit_or_reply(trans, reply_text)
    if BOTLOG:
        await trans.client.send_message(
            BOTLOG_CHATID,
            f"`Translated some {source_lan} stuff to {transl_lan} just now.`",
        )


@zedub.zed_cmd(
    pattern=r"lang trt (.*)",
    command=("lang trt", plugin_category),
    info={
        "header": "لـ تغييـر اللغـة الافتراضيـة لامـر trt",
        "الاستخـدام": "{tr}lang trt ar",
    },
)
async def lang(value):
    global TRT_LANG
    arg = value.pattern_match.group(1).lower()
    if arg in LANGUAGES:
        TRT_LANG = arg
        LANG = LANGUAGES[arg]
    else:
        await edit_or_reply(
            value,
            f"`Invalid Language code !!`\n`Available language codes for TRT`:\n\n`{sorted(LANGUAGES)}`",
        )
        return
    await edit_or_reply(value, f"`Language for Translator changed to {LANG}.`")
    if BOTLOG:
        await value.client.send_message(
            BOTLOG_CHATID, f"`Language for Translator changed to {LANG}.`"
        )
