from asyncio import sleep

from telethon import events

from . import zedub
from ..core.logger import logging
from ..core.managers import edit_or_reply
from ..helpers.utils import _format
from ..sql_helper.globals import addgvar, gvarstatus

from ..sql_helper.autopost_sql import get_all_post
plugin_category = "الادوات"
LOGS = logging.getLogger(__name__)
# الحالـه محفوظـه فـي قاعـدة البيانـات حتـى لا ترجـع مفعّلـه بعـد كل اعـادة تشغيـل
# القيمـه الافتراضيـه مفعّلـه مثـل ما هـو موضـح فـي قائمـة المساعـده
zedself = gvarstatus("ZEDSELF") != "false"

POSC = gvarstatus("Z_POSC") or "(مم|ذاتية|ذاتيه|جلب الوقتيه)"

ZelzalSelf_cmd = (
    "𓆩 ᯓ 𝗦𝗼𝘂𝗿𝗰𝗲 Mido - حفـظ الذاتيـه 🧧 𓆪\n\n"
    "**⪼** `.تفعيل الذاتيه`\n"
    "**لـ تفعيـل الحفظ التلقائي للذاتيـه**\n"
    "**سوف يقوم حسابك بحفظ الذاتيه تلقائياً في حافظة حسابك عندما يرسل لك اي شخص ميديـا ذاتيـه**\n\n"
    "**⪼** `.تعطيل الذاتيه`\n"
    "**لـ تعطيـل الحفظ التلقائي للذاتيـه**\n\n"
    "**⪼** `.ذاتيه`\n"
    "**بالـرد ؏ــلى صـوره ذاتيـه لحفظهـا في حال كان امر الحفظ التلقائي معطـل**\n\n\n"
    "**⪼** `.اعلان`\n"
    "**الامـر + الوقت بالدقائق + الرسـاله**\n"
    "**امـر مفيـد لجماعـة التمويـل لـ عمـل إعـلان مـؤقت بالقنـوات**\n\n"
    "\n 𓆩 𝙎𝙊𝙐𝙍𝘾𝞝 Mido 𓆪"
)

@zedub.zed_cmd(pattern="الذاتيه")
async def cmd(zelzallll):
    await edit_or_reply(zelzallll, ZelzalSelf_cmd)

@zedub.zed_cmd(pattern=f"{POSC}(?: |$)(.*)")
async def oho(event):
    if not event.is_reply:
        return await event.edit("**- ❝ ⌊بالـرد علـى صورة ذاتيـة التدميـر 𓆰...**")
    zzzzl1l = await event.get_reply_message()
    if not zzzzl1l or not zzzzl1l.media:
        return await event.edit("**- ❝ ⌊لا يوجـد ميديـا فـي الرسـالة التـي رددت عليهـا 𓆰...**")
    try:
        pic = await zzzzl1l.download_media()
    except Exception:
        pic = None
    if not pic:
        return await event.edit("**- ❝ ⌊تعـذر تحميـل الميديـا .. قـد تكـون منتهيـة الصلاحيـة 𓆰...**")
    await zedub.send_file("me", pic, caption=f"**⎉╎تم حفـظ الصـورة الذاتيـه .. بنجـاح ☑️𓆰**")
    await event.delete()

@zedub.zed_cmd(pattern="(تفعيل الذاتيه|تفعيل الذاتية)")
async def start_datea(event):
    global zedself
    if zedself:
        return await edit_or_reply(event, "**⎉╎حفظ الذاتيـة التلقـائي .. مفعـله مسبقـاً ☑️**")
    zedself = True
    addgvar("ZEDSELF", "true")
    await edit_or_reply(event, "**⎉╎تم تفعيـل حفظ الذاتيـة التلقائـي .. بنجـاح ☑️**")

@zedub.zed_cmd(pattern="(تعطيل الذاتيه|تعطيل الذاتية)")
async def stop_datea(event):
    global zedself
    if zedself:
        zedself = False
        addgvar("ZEDSELF", "false")
        return await edit_or_reply(event, "**⎉╎تم تعطيـل حفظ الذاتيـة التلقائـي .. بنجـاح ☑️**")
    await edit_or_reply(event, "**⎉╎حفظ الذاتيـة التلقـائي .. معطلـه مسبقـاً ☑️**")

@zedub.on(events.NewMessage(func=lambda e: e.is_private and (e.photo or e.video) and e.media_unread))
async def sddm(event):
    global zedself
    zelzal = event.sender_id
    malath = zedub.uid
    if zelzal == malath:
        return
    if zedself:
        try:
            pic = await event.download_media()
        except Exception:
            return
        if not pic:
            return
        sender = await event.get_sender()
        await zedub.send_file("me", pic, caption=f"ᯓ 𝗦𝗼𝘂𝗿𝗰𝗲 Mido - حفـظ الذاتيـه 🧧 .\n\n⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆\n**⌔╎مࢪحبـاً عـزيـزي المـالك 🫂\n⌔╎ تـم حفـظ الذاتيـة تلقائيـاً .. بنجـاح ☑️** ❝\n**⌔╎المـرسـل** {_format.mentionuser(sender.first_name or 'مستخدم' , sender.id)} .")

#Code For
@zedub.zed_cmd(pattern=r"اعلان (\d*) ([\s\S]*)")
async def selfdestruct(destroy):
    ttl_raw = destroy.pattern_match.group(1)
    message = (destroy.pattern_match.group(2) or "").strip()
    if not ttl_raw or not message:
        return await edit_or_reply(destroy, "**⎉╎الاستخـدام الصحيـح :** `.اعلان` + الوقـت بالدقائـق + الرسـاله\n**مثـال :** `.اعلان 5 مرحبـاً بالجميـع`")
    ttl = int(ttl_raw)
    if ttl <= 0:
        return await edit_or_reply(destroy, "**⎉╎الوقـت يجـب ان يكـون اكبـر مـن صفـر ⏳**")
    zelzal = ttl * 60 #تعييـن الوقـت بالدقائـق بدلاً من الثـوانـي
    try:
        await destroy.delete()
    except Exception:
        pass
    smsg = await destroy.client.send_message(destroy.chat_id, message)
    await sleep(zelzal)
    try:
        await smsg.delete()
    except Exception:
        pass

#Code For
@zedub.zed_cmd(pattern=r"إعلان (\d*) ([\s\S]*)")
async def selfdestruct2(destroy):
    ttl_raw = destroy.pattern_match.group(1)
    message = (destroy.pattern_match.group(2) or "").strip()
    if not ttl_raw or not message:
        return await edit_or_reply(destroy, "**⎉╎الاستخـدام الصحيـح :** `.إعلان` + الوقـت بالدقائـق + الرسـاله\n**مثـال :** `.إعلان 5 مرحبـاً بالجميـع`")
    ttl = int(ttl_raw)
    if ttl <= 0:
        return await edit_or_reply(destroy, "**⎉╎الوقـت يجـب ان يكـون اكبـر مـن صفـر ⏳**")
    zelzal = ttl * 60 #تعييـن الوقـت بالدقائـق بدلاً من الثـوانـي
    text = message + f"\n\n**- هذا الاعلان سيتم حذفه تلقـائيـاً بعـد {ttl} دقائـق ⏳**"
    try:
        await destroy.delete()
    except Exception:
        pass
    smsg = await destroy.client.send_message(destroy.chat_id, text)
    await sleep(zelzal)
    try:
        await smsg.delete()
    except Exception:
        pass


@zedub.on(events.NewMessage(incoming=True))
async def gpost(event):
    if event.is_private:
        return
    chat_id = str(event.chat_id).replace("-100", "")
    channels_set  = get_all_post(chat_id)
    if not channels_set:
        return
    for chat in channels_set:
        if event.media:
            await event.client.send_file(int(chat), event.media, caption=event.text)
        elif not event.media:
            await zedub.send_message(int(chat), event.message)
