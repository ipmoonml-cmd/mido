# Mido ®
# Ported from Zed-Thon (tosha/ media packs).
# Media URLs are public telegra.ph links copied from ZED's resource tables
# (resources/Formation/tosha/) — no credentials, no binaries.

from ..core.managers import edit_or_reply
from ..helpers.utils import reply_id
from . import zedub

plugin_category = "الوسائط"

WALL_MENU = (
    "𓆰 [𝗦𝗼𝘂𝗿𝗰𝗲 Mido - 𝑊𝐴𝐿𝐿𝑃𝐴𝑃𝐸𝑅𝑆 🌁](t.me/Mido) 𓆪\n\n"
    "**⸙ ⏐ قائـمه اوامر خلـفيات شاشـه :**\n\n"
    "⪼ `.خلفيات1`\n\n\n"
    "⪼ `.خلفيات2`\n\n\n"
    "\n\n 𓆩 [𝗦𝗼𝘂𝗿𝗰𝗲 Mido - قنـاة السـورس](t.me/Mido) 𓆪"
)

WALL_BOYS_MENU = (
    "𓆰 [𝗦𝗼𝘂𝗿𝗰𝗲 Mido - 𝑊𝐴𝐿𝐿𝑃𝐴𝑃𝐸𝑅𝑆 🌁](t.me/Mido) 𓆪\n\n"
    "**⸙ ⏐ قائـمة خلفيات شاشـه - شبـابيـه 🙋🏻‍♂ :**\n"
    + "".join(f"⪼ `.و{i}`\n" for i in range(1, 21))
    + "\n\n 𓆩 [𝗦𝗼𝘂𝗿𝗰𝗲 Mido - قنـاة السـورس](t.me/Mido) 𓆪"
)

WALL_GIRLS_MENU = (
    "𓆰 [𝗦𝗼𝘂𝗿𝗰𝗲 Mido - 𝑊𝐴𝐿𝐿𝑃𝐴𝑃𝐸𝑅𝑆 🌁](t.me/Mido) 𓆪\n\n"
    "**⸙ ⏐ قائـمة خلفيات شاشـه - بنـاتيـه 🙋🏻‍♀ :**\n"
    + "".join(f"⪼ `.ب{i}`\n" for i in range(1, 21))
    + "\n\n 𓆩 [𝗦𝗼𝘂𝗿𝗰𝗲 Mido - قنـاة السـورس](t.me/Mido) 𓆪"
)

WALL_BOYS_CAP = "𓆩 𝗦𝗼𝘂𝗿𝗰𝗲 Mido - 𝑊𝐴𝐿𝐿𝑃𝐴𝑃𝐸𝑅𝑆 🙋🏻‍♂🌁 𓆪"
WALL_GIRLS_CAP = "𓆩 𝗦𝗼𝘂𝗿𝗰𝗲 Mido - 𝑊𝐴𝐿𝐿𝑃𝐴𝑃𝐸𝑅𝑆 🙋🏻‍♀🌁 𓆪"

WALLPAPERS_BOYS = [
    "https://telegra.ph/file/b59d38a9c44f6e9347b52.jpg",
    "https://telegra.ph/file/b55112f021e54897e237f.jpg",
    "https://telegra.ph/file/d11122de54132e710fb83.jpg",
    "https://telegra.ph/file/e3e26b84888c3e990b459.jpg",
    "https://telegra.ph/file/f72bb7667ea9a68eaa2d1.jpg",
    "https://telegra.ph/file/26093816ab30116b2e811.jpg",
    "https://telegra.ph/file/4292fc1240077d6953e12.jpg",
    "https://telegra.ph/file/e7011a25c25fc2e9637a4.jpg",
    "https://telegra.ph/file/b773484b1bc6329303bb6.jpg",
    "https://telegra.ph/file/0bab25d64777edc283129.jpg",
    "https://telegra.ph/file/ac292a12db6f75605c426.jpg",
    "https://telegra.ph/file/fcbf01fd2b04677cf052c.jpg",
    "https://telegra.ph/file/c37a58e671c60084a715d.jpg",
    "https://telegra.ph/file/7656498087279db9b086b.jpg",
    "https://telegra.ph/file/d484ea20dfbeb65121ba0.jpg",
    "https://telegra.ph/file/0dcd54ea0a565276f6f2b.jpg",
    "https://telegra.ph/file/e83c229f3aeaedee18116.jpg",
    "https://telegra.ph/file/c070165776c610f458b7f.jpg",
    "https://telegra.ph/file/2080029a99c18ebdc402b.jpg",
    "https://telegra.ph/file/8d721bdb4b143f63d4d3d.jpg",
]

WALLPAPERS_GIRLS = [
    "https://telegra.ph/file/ffae98067bd3efb528284.jpg",
    "https://telegra.ph/file/9470a220d7420244e5a64.jpg",
    "https://telegra.ph/file/a49a4c2f8921a5a5cee05.jpg",
    "https://telegra.ph/file/9bead67a5f6d1c53560c7.jpg",
    "https://telegra.ph/file/538ef2ae15e51dc526be7.jpg",
    "https://telegra.ph/file/17e973f16a9eebcf70c22.jpg",
    "https://telegra.ph/file/6236764fb3be85d57deaa.jpg",
    "https://telegra.ph/file/334d067c43846ff432c1e.jpg",
    "https://telegra.ph/file/7be323a779c02db94a2de.jpg",
    "https://telegra.ph/file/9c4e1be604fb89759298d.jpg",
    "https://telegra.ph/file/95e281893bbaedbe2daaf.jpg",
    "https://telegra.ph/file/19b54dc29a2105bdcae1c.jpg",
    "https://telegra.ph/file/ef56fd4e929f215a2a618.jpg",
    "https://telegra.ph/file/b1ee07efe62ac7b32f9e5.jpg",
    "https://telegra.ph/file/079cda38ee5bae4cbcf52.jpg",
    "https://telegra.ph/file/72ed680295480bf6c8a9b.jpg",
    "https://telegra.ph/file/5b82739d794660510c14e.jpg",
    "https://telegra.ph/file/d48ee3499815fe59c0a08.jpg",
    "https://telegra.ph/file/b775f526e865adc920b53.jpg",
    "https://telegra.ph/file/9963f3707b4dc49588e31.jpg",
]


@zedub.zed_cmd(
    pattern=r"م31$",
    command=("م31", plugin_category),
    info={"header": "لـ عـرض قائمـة اوامـر الخلفيـات", "الاستخـدام": "{tr}م31"},
)
async def wall_menu(zalzal):
    await edit_or_reply(zalzal, WALL_MENU)


@zedub.zed_cmd(
    pattern=r"خلفيات1$",
    command=("خلفيات1", plugin_category),
    info={"header": "لـ عـرض قائمـة خلفيـات شبابيـة", "الاستخـدام": "{tr}خلفيات1"},
)
async def wall_boys_menu(zalzal):
    await edit_or_reply(zalzal, WALL_BOYS_MENU)


@zedub.zed_cmd(
    pattern=r"خلفيات2$",
    command=("خلفيات2", plugin_category),
    info={"header": "لـ عـرض قائمـة خلفيـات بناتيـة", "الاستخـدام": "{tr}خلفيات2"},
)
async def wall_girls_menu(zalzal):
    await edit_or_reply(zalzal, WALL_GIRLS_MENU)


def _register_wallpaper(cmd, url, caption):
    @zedub.zed_cmd(
        pattern=rf"{cmd}$",
        command=(cmd, plugin_category),
        info={"header": "لـ ارسـال خلفيـة شاشـة", "الاستخـدام": "{tr}" + cmd},
    )
    async def send_wallpaper(event, _url=url, _cap=caption):
        if event.fwd_from:
            return
        reply_to = await reply_id(event)
        await event.client.send_file(
            event.chat_id, _url, caption=f"**{_cap}**\n", reply_to=reply_to
        )

    return send_wallpaper


for _i, _url in enumerate(WALLPAPERS_BOYS, start=1):
    _register_wallpaper(f"و{_i}", _url, WALL_BOYS_CAP)
for _i, _url in enumerate(WALLPAPERS_GIRLS, start=1):
    _register_wallpaper(f"ب{_i}", _url, WALL_GIRLS_CAP)
