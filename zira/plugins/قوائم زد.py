# Mido ®
# Ported from Zed-Thon (الهمسه.py م21 / الالعاب.py م22 / tosha/ثيمات.py م30).
# Pure text menus — rebranded to Mido; the م22 list uses Mido's actual
# command names (.كرة instead of ZED's .قدم; the rest already exist in Mido).

from ..core.managers import edit_or_reply
from . import zedub

plugin_category = "القوائم"

WHISPER_MENU = (
    "𓆰 𝗦𝗢𝗨𝗥𝗖𝗘 Mido - 𝑺𝑬𝑪𝑹𝑬𝑻 𝑴𝑺𝑮 𓆪\n"
    "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n"
    "**⌔∮ قائـمه اوامر الهمسه :** \n"
    "⪼ `.همسه` لارسال همسه عن طريق البوت المساعد\n"
    "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n"
    "𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 Mido - [قناة السورس](t.me/Mido) 𓆪"
)

GAMES_MENU = (
    "𓆰 [𝑺𝑶𝑼𝑹𝑪𝑬 Mido - 𝑪𝑶𝑴𝑴𝑨𝑵𝑫𝑺](t.me/Mido) 𓆪\n\n\n"
    "**⌔∮ قائـمه اوامر الالعاب :** \n\n"
    "⪼ `.بلاي` لعرض قائمـة الالعـاب الاحترافيـه\n"
    "⪼ `.كت` لعبـة كـت تـويت \n"
    "⪼ `.اكس او`\n"
    "⪼ `.سهم`\n"
    "⪼ `.نرد`\n"
    "⪼ `.سله`\n"
    "⪼ `.كرة`\n"
    "⪼ `.حظ` \n\n"
    "𓆩 [𝗦𝗢𝗨𝗥𝗖𝗘 Mido - قنـاة السـورس](t.me/Mido) 𓆪"
)

THEMES_MENU = (
    "𓆰 [𝗦𝗢𝗨𝗥𝗖𝗘 Mido - 𝙏𝙃𝙀𝙈𝙀 ثيمـات](t.me/Mido) 𓆪\n\n"
    "**⌔∮ قائـمه اوامر الثيمات :**\n\n"
    "⪼ `.ثيمات`\n\n\n\n\n"
    " 𓆩 [𝗦𝗢𝗨𝗥𝗖𝗘 Mido - قنـاة السـورس](t.me/Mido) 𓆪"
)


@zedub.zed_cmd(
    pattern=r"م21$",
    command=("م21", plugin_category),
    info={"header": "لـ عـرض قائمـة اوامـر الهمسـه", "الاستخـدام": "{tr}م21"},
)
async def whisper_menu(tosh):
    await edit_or_reply(tosh, WHISPER_MENU)


@zedub.zed_cmd(
    pattern=r"م22$",
    command=("م22", plugin_category),
    info={"header": "لـ عـرض قائمـة اوامـر الالعـاب", "الاستخـدام": "{tr}م22"},
)
async def games_menu(tosh):
    await edit_or_reply(tosh, GAMES_MENU)


@zedub.zed_cmd(
    pattern=r"م30$",
    command=("م30", plugin_category),
    info={"header": "لـ عـرض قائمـة اوامـر الثيمـات", "الاستخـدام": "{tr}م30"},
)
async def themes_menu(tosh):
    await edit_or_reply(tosh, THEMES_MENU)
