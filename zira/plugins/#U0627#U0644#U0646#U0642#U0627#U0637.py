import asyncio
import time
import re
from telethon import events
from telethon.errors import FloodWaitError
from telethon.tl.functions.messages import GetHistoryRequest
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest
from telethon.tl.functions.users import GetFullUserRequest

from . import zedub
from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..sql_helper.globals import addgvar, delgvar, gvarstatus
from ..helpers.utils import reply_id
estithmar = False
ratp = False
thifts = False
bahsees = False

ZelzalCoins_cmd = (
    "ᯓ 𝗦𝗼𝘂𝗿𝗰𝗲 Mido - اوامـر تجميـع النقـاط 𓆪\n\n"
    "**⎉╎قـائمـة اوامـر تجميـع نقـاط العـاب بـوت وعـد🦾 :** \n\n"
    "`.بخشيش وعد`\n"
    "`.راتب وعد`\n"
    "`.استثمار وعد`\n"
    "`.كلمات وعد`\n"
    "**⪼ لـ تجميـع نقـاط العـاب في بوت وعـد تلقائيـاً ✓ ..قم بـ اضافة البوت في مجموعة جديدة ثم ارسل**\n"
    "**الامـر + عـدد الاعـادة للامـر**\n"
    "**⪼ مثــال :**\n"
    "`.راتب وعد 50`\n\n\n"
    "**- مـلاحظــه :**\n"
    "**⪼ سيتم اضـافـه المزيـد من البوتـات بالتحديثـات الجايـه .. اذا تريـد اضافـة بـوت محـدد راسـل مطـور السـورس @M_O_EG**"
)

# Code by @r0r77 & @Dar4k
@zedub.zed_cmd(pattern=r"بخشيش وعد(?:\s|$)([\s\S]*)")
async def baqshis(event):
    global bahsees
    if not event.is_group:
        return await edit_or_reply(event, "**⎉╎ الامـر خاص بـ المجموعات فقـط ؟!**")
    await event.delete()
    if not bahsees:
        bahsees = True
        await the_bahsees(event)
async def the_bahsees(event):
    await event.respond('بخشيش')
    await asyncio.sleep(660)
    global bahsees
    if bahsees:
        await the_bahsees(event)
@zedub.zed_cmd(pattern=r"ايقاف بخشيش وعد(?:\s|$)([\s\S]*)")
async def baqshis(event):
    global bahsees
    bahsees = False
    await event.edit("**⎉╎تم إيقـاف تجميـع البخشيش  .. بنجـاح ✓** ")

@zedub.zed_cmd(pattern=r"سرقة وعد(?:\s|$)([\s\S]*)")
async def thift(event):
    global thifts
    message = event.pattern_match.group(1).strip()
    if not message:
        await edit_or_reply(event, "**⎉╎قم بكتابة ايدي الشخص مع الامـر ؟!**")
        return
    await event.delete()
    if not thifts:
        thifts = True
        if event.is_group:
            await send_message(event, message)

async def send_message(event, message):
    await event.respond(f"زرف {message}")
    await asyncio.sleep(660)
    global thifts
    if thifts:
        await send_message(event, message)

@zedub.zed_cmd(pattern=r"ايقاف سرقة وعد(?:\s|$)([\s\S]*)")
async def Reda(event):
    global thifts
    thifts = False
    await event.edit("**⎉╎تم إيقـاف السرقة  .. بنجـاح ✓**")
client = zedub

@zedub.zed_cmd(pattern=r"راتب وعد(?:\s|$)([\s\S]*)")
async def thift(event):
    global ratp
    if not event.is_group:
        return await edit_or_reply(event, "**⎉╎ الامـر خاص بـ المجموعات فقـط ؟!**")
    await event.delete()
    if not ratp:
        ratp = True
        await the_ratp(event)

async def the_ratp(event):
    await event.respond('راتب')
    await asyncio.sleep(660)
    global ratp
    if ratp:
        await the_ratp(event)
@zedub.zed_cmd(pattern=r"ايقاف راتب وعد(?:\s|$)([\s\S]*)")
async def thift(event):
    global ratp
    ratp = False
    await event.edit("**تم تعطيل راتب وعد بنجاح ✅**")

@zedub.zed_cmd(pattern=r"كلمات وعد(?:\s|$)([\s\S]*)")
async def waorwaad(event):
    count_text = (event.pattern_match.group(1) or "").strip()
    try:
        count = int(count_text.split()[0]) if count_text else 0
    except ValueError:
        count = 0
    if count <= 0:
        await edit_or_reply(
            event,
            "**⎉╎قم بكتابة عدد مرات التكرار مع الامـر ؟!**\n"
            "**⪼ مثــال :** `.كلمات وعد 10`",
        )
        return
    for i in range(count):
        chat = event.chat_id
        await zedub.send_message(chat, "كلمات")
        await asyncio.sleep(0.5)
        masg = await zedub.get_messages(chat, limit=1)
        if not masg or not masg[0].message:
            await edit_or_reply(
                event, "**⎉╎لم يصل رد من بوت وعد بالشكل المتوقع ؟!**"
            )
            return
        masg = ("".join(masg[0].message.split(maxsplit=3)[3:])).split(" ", 2)
        if not masg or not masg[0]:
            await edit_or_reply(
                event, "**⎉╎رد بوت وعد ليس بالشكل المتوقع ؟!**"
            )
            return
        if len(masg) == 1:
            msg = masg[0]
        elif len(masg) == 2:
            msg = masg[0]
        else:
            msg = masg[0] + " " + masg[1]
        await zedub.send_message(chat, msg)

@zedub.zed_cmd(pattern="استثمار وعد")
async def _(event):
    if not event.is_group:
        return await edit_or_reply(event, "**⎉╎امر الاستثمار يمكنك استعماله في المجموعات فقط 🖤**")
    await event.delete()
    global estithmar
    estithmar = True
    while estithmar:
        await event.client.send_message(event.chat_id, "فلوسي")
        await asyncio.sleep(4)
        zzzthon = await event.client.get_messages(event.chat_id, limit=1)
        zzzthon = zzzthon[0].message
        zzzthon = ("".join(zzzthon.split(maxsplit=2)[2:])).split(" ", 2)
        zedub = zzzthon[0]
        if zedub.isdigit() and int(zedub) > 500000000:
            await event.client.send_message(event.chat_id,f"استثمار {zedub}")
            await asyncio.sleep(5)
            zzthon = await event.client.get_messages(event.chat_id, limit=1)
            await zzthon[0].click(text="اي ✅")
        else:
            await event.client.send_message(event.chat_id, f"استثمار {zedub}")
        await asyncio.sleep(1210)
@zedub.zed_cmd(pattern="ايقاف استثمار وعد")
async def stop_wad(event):
    global estithmar
    estithmar = False
    await event.edit("**⎉╎تم إيقـاف استثمار وعـد  .. بنجـاح ✓**")

@zedub.zed_cmd(pattern="اوامر النقاط")
async def cmd(zelzallll):
    await edit_or_reply(zelzallll, ZelzalCoins_cmd)

@zedub.zed_cmd(pattern="اوامر التجميع")
async def cmd(zelzallll):
    await edit_or_reply(zelzallll, ZelzalCoins_cmd)
