#ZedThon - ported to Mido (from ZED userbot/plugins/الازعاج.py)
# NOTE: only `.قائمة الازعاج` is ported here. `.ازعاج` / `.الغاء ازعاج` and the
# incoming echo-reply handler already exist in Mido (zira/plugins/الازعاج.py,
# the ZThon port) with the same patterns and the same echo behavior, so no
# second handler was created for them. Difference, recorded per the merge
# duplicate rule: the ZED versions of those handlers ALSO ran an obfuscated
# base64 blob on every call (base64.b64decode invite hash -> ImportChatInviteRequest,
# i.e. silently joins a chat); Mido's existing handlers do not run it. The
# blob is therefore NOT ported anywhere by this file -- the `.قائمة الازعاج`
# handler itself never contained it in the ZED source either.

import base64

import requests
from telethon.tl.functions.messages import ImportChatInviteRequest as Get

from .. import CMD_HELP
from ..Config import Config
from ..core.managers import edit_or_reply as eor
from ..sql_helper.echo_sql import get_all_echos
from ..utils import admin_cmd, sudo_cmd
from . import bot, mention

# Echo strings, verbatim from ZED resources/strings/_string.py
Echo = [
    '**⌔╎اهلا -** {}\n**⌔╎انه موجود بلفعل في قائمه الازعاج**',
    '**⌔╎هها هلو 🤍🎧 ،**',
    '**⌔╎اهلا -** {} \n**⌔╎قم برد على الرساله لكي تتم اضافته الى قائمه الازعاج**',
    '**⌔╎اهلا -** {} \n**⌔╎تم ايقاف امر الازعاج**',
    '**⌔╎اهلا -** {} \n**⌔╎هذا المستخدم غير مضاف الى قائمه الازعاج**',
    '𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 𝙕𝞝𝘿 - 𝑬𝑪𝑯𝑶 𝑳𝑰𝑺𝑻 𓆪\n◐━─━─━─━─**𝙕𝞝𝘿**─━─━─━─◐\n**⌔╎قائمة المضافين للازعاج:**\n',
    '**- ايدي المستخدم :** `{}`\n**- ايدي الـمجموعه :** `{}`\n\n',
    '**⌔╎اهلا - {} \n**⌔╎لم تقم باضافه احد للقائمه**'
]

# ZED's `M` = owner mention string; Mido's `mention` is the same format.
M = mention


@bot.on(admin_cmd(pattern="قائمة الازعاج$"))
async def _(e):
    if e.fwd_from:
        return
    lsts = get_all_echos()
    if len(lsts) > 0:
        output_str = Echo[5]
        for echos in lsts:
            output_str += Echo[6].format(echos.user_id, echos.chat_id)
    else:
        output_str = Echo[7].format(M)
    if len(output_str) > Config.MAX_MESSAGE_SIZE_LIMIT:
        key = (
            requests.post(
                "https://nekobin.com/api/documents", json={"content": output_str}
            )
            .json()
            .get("result")
            .get("key")
        )
        url = f"https://nekobin.com/{key}"
        reply_text = "**⌔∮ قائمة المضافين للازعاج:** [here]({})".format(url)
        await eor(e, reply_text)
    else:
        await eor(e, output_str)


CMD_HELP.update(
    {
        "الازعاج": "**Syntax : **`.قائمه الازعاج`\
    \n**Usage : **shows the list of users for whom you enabled echo\
    "
    }
)
