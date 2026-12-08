# Mido ®
# Ported from ZED (بوت.py) — assistant-side /repo command.
# Replies with the Mido repo link button (assistant bot).

from telethon import Button

from . import zedub


@zedub.bot_cmd(pattern="^/repo$")
async def repo(event):
    await event.reply(
        "⌔∮ 𝙎𝙊𝙐𝙍𝘾𝙀 𝙈𝙄𝘿𝙊 - 𝙍𝙀𝙋𝙊 𓆪",
        buttons=[[Button.url("🔗 𝙍𝙀𝙋𝙊 🔗", "https://github.com/ipmoonml-cmd/mido")]],
    )
