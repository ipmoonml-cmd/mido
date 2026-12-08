# Mido ®
# Ported from ZED (الهمسه.py) — info card .الهمسه only.
# ZED's .همسه card is NOT ported: Mido's الهمسه.py already has a real .همسه
# (whisper via the assistant bot) and .اهمس. ZED's .م21 is NOT ported either:
# Mido's قوائم زد.py already has .م21 (ported in the earlier merge).
# The card text mentions the third-party whisper bot @zzll_bot (info only, no conversation).

from . import zedub

from ..core.managers import edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "البوت"

WPIC = "https://telegra.ph/file/69eb51863df0bd57d31d7.jpg"
T = "𓆰 𝗦𝗢𝗨𝗥𝗖𝗘 𝙈𝙄𝘿𝙊 - 𝑺𝑬𝑪𝑹𝑬𝑻 𝑴𝑺𝑮 𓆪\n𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n**⌔∮ قائـمه اوامر الهمسه :** \n⪼ `.الهمسه` لعرض كيفيه ارسال الهمسه من بوتك\n⪼ `.همسه` لارسال همسه عن طريق بوت الهمسه  \n𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 𝙈𝙄𝘿𝙊 - [قناة السورس](t.me/Mido) 𓆪"

WHISPER_INFO = (
    "**- يمكنك ارسال همسة لعده اشخاص مره واحده**\n"
    "**- يمكنك همس ( ملصق - صوره - صوت - متحرك - فيديو ) فقط ارسل كلمة همسه للبوت** @zzll_bot \n"
    "**- يوصل اشععار من شاهد همستك فقط اذا كانت الهمسه نص**\n\n"
    "**-ميزه ممطروقه بالبوت :**\n"
    "**يمكنك عمل همسه بالرد ع الشخص فقط اضف البوت للمجموعه وقم بالرد ع الشخص بكلمة همسه 🧸🎁**\n\n"
    "𓆰 𝗦𝗢𝗨𝗥𝗖𝗘 𝙈𝙄𝘿𝙊 -** Mido\n"
    "**- قم بنسخ :**\n `@zzll_bot الرساله ثم معرف الشخص`"
)


@zedub.zed_cmd(
    pattern=r"الهمسه$",
    command=("الهمسه", plugin_category),
    info={
        "header": "لـ كيفية ارسال الهمسه",
        "الاستخـدام": "{tr}الهمسه",
    },
)
async def _(event):
    if event.fwd_from:
        return
    ld = await reply_id(event)
    if WPIC:
        await event.client.send_file(event.chat_id, WPIC, caption=WHISPER_INFO, reply_to=ld)
