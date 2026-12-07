# Mido ®
# Ported from Zed-Thon (حاسبه.py).
# Commands: .حاسبه <expression> (alias of Mido's .احسب) | .م23 (calculator menu)
# The evaluation logic mirrors Mido's own الحاسبة.py (owner-only exec).

import io
import sys
import traceback

from ..core.managers import edit_or_reply
from . import zedub

plugin_category = "الادوات"

CALC_MENU = (
    "𓆰 𝗦𝗢𝗨𝗥𝗖𝗘 Mido - 𝑪𝑨𝑳𝑪𝑼𝑳𝑨𝑻𝑶𝑹 𓆪\n"
    "◐━─━─━─━─**Mido**─━─━─━─━◐\n"
    "**⌔∮قائـمه اوامر الحاسبه :** \n"
    "⪼ `.حاسبه` + المعادله \n"
    "◐━─━─━─━─**Mido**─━─━─━─━◐\n"
    "𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 Mido 𓆪"
)


@zedub.zed_cmd(
    pattern=r"حاسبه (.*)",
    command=("حاسبه", plugin_category),
    info={
        "header": "لـ حل المعـادلات والمسائـل الرياضيـه",
        "الاستخـدام": "{tr}حاسبه 2+9",
    },
)
async def _(ics):
    tosh = ics.text.split(" ", maxsplit=1)[1]
    event = await edit_or_reply(ics, "**⌔∮ جاري الحل… **")
    old_stderr = sys.stderr
    old_stdout = sys.stdout
    redirected_output = sys.stdout = io.StringIO()
    redirected_error = sys.stderr = io.StringIO()
    stdout, stderr, exc = None, None, None
    kim = "print(%s)" % tosh
    try:
        await aexec(kim, event)
    except Exception:
        exc = traceback.format_exc()
    stdout = redirected_output.getvalue()
    stderr = redirected_error.getvalue()
    sys.stdout = old_stdout
    sys.stderr = old_stderr
    evaluation = ""
    if exc:
        evaluation = exc
    elif stderr:
        evaluation = stderr
    elif stdout:
        evaluation = stdout
    else:
        evaluation = "اسف لايمكنني حلها"
    final_output = (
        "**📟╎المعـادلـة ⇜** `{}` \n\n**💡╎الحـل ⇜** `{}` \n".format(tosh, evaluation)
    )
    await event.edit(final_output)


async def aexec(code, event):
    exec("async def __aexec(event): " + "".join(f"\n {l}" for l in code.split("\n")))
    return await locals()["__aexec"](event)


@zedub.zed_cmd(
    pattern=r"م23$",
    command=("م23", plugin_category),
    info={
        "header": "لـ عـرض قائمـة اوامـر الحاسبـة",
        "الاستخـدام": "{tr}م23",
    },
)
async def calc(cmd):
    await edit_or_reply(cmd, CALC_MENU)
