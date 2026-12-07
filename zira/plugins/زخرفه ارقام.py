# Mido ®
# Ported from Zed-Thon (زغارف1.py + زغارف2.py).
# Commands: .زخرفه1 … .زخرفه16 — Latin-letter font styles.
# Adapted: uses Mido's own zira/helpers/fonts.py (identical tables);
# mapping is done char-by-char (upstream mutated the string while
# iterating over it, which re-replaced already-styled characters).

import random

from ..core.managers import edit_or_reply
from ..helpers import fonts
from . import zedub

plugin_category = "الزخرفه"

# (command, style font table, index table)
_STYLES = [
    ("زخرفه1", fonts.musicalfont, fonts.normalfont),
    ("زخرفه2", fonts.ancientfont, fonts.normalfont),
    ("زخرفه4", fonts.smallcapsfont, fonts.normaltext),
    ("زخرفه5", fonts.bubblesblackfont, fonts.normaltext),
    ("زغرفه6", fonts.bubblesfont, fonts.normaltext),
    ("زغرفه7", fonts.tantextfont, fonts.normaltext),
    ("زغرفه8", fonts.littleboxtextfont, fonts.normaltext),
    ("زغرفه9", fonts.smothtextfont, fonts.normaltext),
    ("زغرفه10", fonts.egyptfontfont, fonts.normaltext),
    ("زغرفه11", fonts.nightmarefont, fonts.normaltext),
    ("زغرفه12", fonts.hwcapitalfont, fonts.normaltext),
    ("زغرفه13", fonts.doubletextfont, fonts.normaltext),
    ("زغرفه15", fonts.ghostfontfont, fonts.normaltext),
    ("زغرفه16", fonts.hwslfont, fonts.normaltext),
]


async def _get_text(event):
    args = event.pattern_match.group(1)
    if not args:
        reply = await event.get_reply_message()
        if reply and reply.text:
            args = reply.text
    return args


def _stylish(text, styled, normal):
    mapping = {normal[i]: styled[i] for i in range(min(len(normal), len(styled)))}
    return "".join(mapping.get(ch, ch) for ch in text.lower())


def _register(cmd, styled, normal):
    @zedub.zed_cmd(
        pattern=rf"{cmd}(?: |$)(.*)",
        command=(cmd, plugin_category),
        info={
            "header": f"لـ زغرفـة النـص بالستايـل {cmd}",
            "الاستخـدام": "{tr}" + cmd + " + النص او بالـرد ع رسالـة",
        },
    )
    async def stylish_generator(event, _styled=styled, _normal=normal):
        args = await _get_text(event)
        if not args:
            await edit_or_reply(event, "What I am Supposed to change give text")
            return
        await edit_or_reply(event, _stylish("  ".join(args), _styled, _normal))

    return stylish_generator


for _cmd, _styled, _normal in _STYLES:
    _register(_cmd, _styled, _normal)


@zedub.zed_cmd(
    pattern=r"زخرفه3(?: |$)(.*)",
    command=("زخرفه3", plugin_category),
    info={
        "header": "لـ زغرفـة النـص بستايـل vapor (احرف عريضـة)",
        "الاستخـدام": "{tr}زخرفه3 + النص او بالـرد ع رسالـة",
    },
)
async def vapor(vpr):
    reply_text = []
    textx = await vpr.get_reply_message()
    message = vpr.pattern_match.group(1)
    if message:
        pass
    elif textx:
        message = textx.text
    else:
        await edit_or_reply(vpr, "`Ｇｉｖｅ ｓｏｍｅ ｔｅｋｔ ｆｏｒ ｖａｐｏｒ！`")
        return
    for charac in message:
        if 0x21 <= ord(charac) <= 0x7F:
            reply_text.append(chr(ord(charac) + 0xFEE0))
        elif ord(charac) == 0x20:
            reply_text.append(chr(0x3000))
        else:
            reply_text.append(charac)
    await edit_or_reply(vpr, "".join(reply_text))


@zedub.zed_cmd(
    pattern=r"زخرفه14(?: |$)(.*)",
    command=("زخرفه14", plugin_category),
    info={
        "header": "لـ زغرفـة النـص بستايـل spongemock (احرف متبدلـة)",
        "الاستخـدام": "{tr}زخرفه14 + النص او بالـرد ع رسالـة",
    },
)
async def spongemocktext(mock):
    message = mock.pattern_match.group(1)
    textx = await mock.get_reply_message()
    if message:
        pass
    elif textx:
        message = textx.text
    else:
        await edit_or_reply(mock, "`gIvE sOMEtHInG tO MoCk!`")
        return
    reply_text = []
    for charac in message:
        if charac.isalpha() and random.randint(0, 1):
            to_app = charac.upper() if charac.islower() else charac.lower()
            reply_text.append(to_app)
        else:
            reply_text.append(charac)
    await edit_or_reply(mock, "".join(reply_text))
