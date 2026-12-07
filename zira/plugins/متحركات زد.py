# Mido ®
# Ported from Zed-Thon (tosha/ media packs).
# Media URLs are public telegra.ph links copied from ZED's resource tables
# (resources/Formation/tosha/) — no credentials, no binaries.

from ..core.managers import edit_or_reply
from ..helpers.utils import reply_id
from . import zedub

plugin_category = "التسليه"

GIF_MENU = (
    "𓆰 𝑺𝑶𝑼𝑹𝑪𝑬 Mido - 𝑪𝑶𝑴𝑴𝑨𝑵𝑫𝑺 𓆪\n"
    "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n"
    "**⌔∮ قائـمه اوامر المتحركات :**\n"
    "⪼ `.متحركات تمبلر`\n"
    "⪼ `.متحركات كيوت`\n"
    "⪼ `.متحركات تحشيش`\n"
    "⪼ `.متحركات حب`\n"
    "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n"
    "𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 Mido 𓆪"
)


def _gif_menu(title, prefix, count):
    return (
        "𓆰 𝑺𝑶𝑼𝑹𝑪𝑬 Mido - 𝑪𝑶𝑴𝑴𝑨𝑵𝑫𝑺 𓆪\n"
        "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n"
        f"**⌔∮ قائـمه {title} :**\n"
        + "".join(f"⪼ `.{prefix}{i}`\n" for i in range(1, count + 1))
        + "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n"
        "𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 Mido 𓆪"
    )


GIF_TUMBLR_MENU = _gif_menu("متحركات تمبلر", "ت", 7)
GIF_CUTE_MENU = _gif_menu("متحركات كيوت", "ك", 7)
GIF_FUNNY_MENU = _gif_menu("متحركات تحشيش", "ش", 7)
GIF_LOVE_MENU = _gif_menu("متحركات حـب", "ح", 7)

GIF_TUMBLR = [
    "https://telegra.ph/file/0f57dc58339a693ae3db2.mp4",
    "https://telegra.ph/file/6e707dc14cb918cd765fb.mp4",
    "https://telegra.ph/file/ecf8aa1a881954a9ed196.mp4",
    "https://telegra.ph/file/dccf11fffd3abda4a4f29.mp4",
    "https://telegra.ph/file/4e6d2784767f22c707883.mp4",
    "https://telegra.ph/file/7fa9b1905df5840c7c77a.mp4",
    "https://telegra.ph/file/6efa916e79bdf7fe3fba4.mp4",
]

GIF_CUTE = [
    "https://telegra.ph/file/eea08954a3f302fc9add0.mp4",
    "https://telegra.ph/file/834d5db098aacb76f91dd.mp4",
    "https://telegra.ph/file/78185fe07950955f07e74.mp4",
    "https://telegra.ph/file/dccf11fffd3abda4a4f29.mp4",
    "https://telegra.ph/file/48c31877954d9fb53ee1f.mp4",
    "https://telegra.ph/file/c7fe5c6b44a09754ad5c8.mp4",
    "https://telegra.ph/file/787f0c1d759a8b4faa0fc.mp4",
]

GIF_FUNNY = [
    "https://telegra.ph/file/3e3b43a98f6a5df9b5e37.mp4",
    "https://telegra.ph/file/dd869994b03f44294456b.mp4",
    "https://telegra.ph/file/07031f89ff27211f5ef17.mp4",
    "https://telegra.ph/file/0af7221e017d33add63d2.mp4",
    "https://telegra.ph/file/3029cd01f37bedf2bbab9.mp4",
    "https://telegra.ph/file/1bf1dbb6ec2779b213a1b.mp4",
    "https://telegra.ph/file/bb20716ba156148343534.mp4",
]

GIF_LOVE = [
    "https://telegra.ph/file/94babbfd42f85e0ca2bf9.mp4",
    "https://telegra.ph/file/b7054d92c5f43927e1ed7.mp4",
    "https://telegra.ph/file/07dc9daae7725a19bd5c4.mp4",
    "https://telegra.ph/file/27c3ecf2da19e5b7a6052.mp4",
    "https://telegra.ph/file/5596b00a0345fda48c1bf.mp4",
    "https://telegra.ph/file/b7e50c0d28546e9377973.mp4",
    "https://telegra.ph/file/205b69089dac36f9aaea5.mp4",
]


@zedub.zed_cmd(
    pattern=r"م20$",
    command=("م20", plugin_category),
    info={"header": "لـ عـرض قائمـة اوامـر المتحركـات", "الاستخـدام": "{tr}م20"},
)
async def gif_menu(tosh):
    await edit_or_reply(tosh, GIF_MENU)


@zedub.zed_cmd(
    pattern=r"متحركات تمبلر$",
    command=("متحركات تمبلر", plugin_category),
    info={"header": "لـ عـرض قائمـة متحركـات تمبلـر", "الاستخـدام": "{tr}متحركات تمبلر"},
)
async def gif_tumblr_menu(tosh):
    await edit_or_reply(tosh, GIF_TUMBLR_MENU)


@zedub.zed_cmd(
    pattern=r"متحركات كيوت$",
    command=("متحركات كيوت", plugin_category),
    info={"header": "لـ عـرض قائمـة متحركـات كيـوت", "الاستخـدام": "{tr}متحركات كيوت"},
)
async def gif_cute_menu(tosh):
    await edit_or_reply(tosh, GIF_CUTE_MENU)


@zedub.zed_cmd(
    pattern=r"متحركات تحشيش$",
    command=("متحركات تحشيش", plugin_category),
    info={"header": "لـ عـرض قائمـة متحركـات تحشيـش", "الاستخـدام": "{tr}متحركات تحشيش"},
)
async def gif_funny_menu(tosh):
    await edit_or_reply(tosh, GIF_FUNNY_MENU)


@zedub.zed_cmd(
    pattern=r"متحركات حب$",
    command=("متحركات حب", plugin_category),
    info={"header": "لـ عـرض قائمـة متحركـات حـب", "الاستخـدام": "{tr}متحركات حب"},
)
async def gif_love_menu(tosh):
    await edit_or_reply(tosh, GIF_LOVE_MENU)


def _register_gif(cmd, url, caption):
    @zedub.zed_cmd(
        pattern=rf"{cmd}$",
        command=(cmd, plugin_category),
        info={"header": "لـ ارسـال متحركـة", "الاستخـدام": "{tr}" + cmd},
    )
    async def send_gif(event, _url=url, _cap=caption):
        if event.fwd_from:
            return
        reply_to = await reply_id(event)
        await event.client.send_file(
            event.chat_id, _url, caption=_cap, reply_to=reply_to
        )

    return send_gif


for _i, _url in enumerate(GIF_TUMBLR, start=1):
    _register_gif(f"ت{_i}", _url, f"𓆩𝑺𝑶𝑼𝑹𝑪𝑬 Mido - 𝑻𝑼𝑴𝑩𝑳𝑹 𝑮𝑰𝑭𓆪\n**↫ المتـحركه {_i} 𓆰.**")
for _i, _url in enumerate(GIF_CUTE, start=1):
    _register_gif(f"ك{_i}", _url, f"𓆩 𝑺𝑶𝑼𝑹𝑪𝑬 Mido - 𝑪𝑼𝑻𝑬 𝑮𝑰𝑭 𓆪\n**↫ المتـحركه {_i} 𓆰.**")
for _i, _url in enumerate(GIF_FUNNY, start=1):
    _register_gif(f"ش{_i}", _url, f"𓆩𝑺𝑶𝑼𝑹𝑪𝑬 Mido - F𝐔𝑵𝑵𝒀 𝑮𝑰𝑭𓆪\n**↫ المتـحركه {_i} 𓆰.**")
for _i, _url in enumerate(GIF_LOVE, start=1):
    _register_gif(f"ح{_i}", _url, f"𓆩𝑺𝑶𝑼𝑹𝑪𝑬 Mido - 𝑳𝑶𝑽𝑬 𝑮𝑰𝑭𓆪\n**↫ المتـحركه {_i} 𓆰.**")
