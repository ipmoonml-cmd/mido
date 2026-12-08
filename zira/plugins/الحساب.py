# profile code for -<*>- SOURCE 𝙕𝞝𝘿𝙏𝙃𝙊𝙉 -<*>- #
# ported to Mido (from ZED userbot/plugins/الحساب.py)
# NOTE: only the commands NOT already in Mido are ported here:
#   .a2c / .جلب صوره / .تهيئه / .كروباتي
# NOT ported (already in Mido, same pattern + same behavior):
#   .ضع بايو / .ضع اسم / .ضع معرف / .الحساب -> zira/plugins/البروفايل.py
#   .افاتار -> zira/plugins/افاتار.py
# Import-level fixes vs the ZED source (behavior unchanged):
#   - added `import asyncio` (source used asyncio.sleep without importing it)
#   - added `logger` (source used logger.warn without defining it)

import asyncio
import os

from telethon import functions
from telethon.tl.functions.channels import GetAdminedPublicChannelsRequest
from telethon.tl.functions.photos import DeletePhotosRequest, GetUserPhotosRequest
from telethon.tl.types import InputPhoto

from .. import CMD_HELP
from ..Config import Config
from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply
from ..utils import admin_cmd
from . import bot

logger = logging.getLogger(__name__)

# ====================== CONSTANT ===============================
INVALID_MEDIA = "```The extension of the media entity is invalid.```"
PP_CHANGED = "** ⪼ تم تغير صورة حسابك بنجاح 𓆰،**"
PP_TOO_SMOL = "** ⪼ هذه الصوره صغيره جدا قم بختيار صوره اخرى  𓆰،**"
PP_ERROR = "** ⪼ حدث خطا اثناء معالجه الصوره  𓆰،**"
BIO_SUCCESS = "** ⪼ تم تغير بايو حسابك بنجاح 𓆰،**"
NAME_OK = "** ⪼ تم تغير اسم حسابك بنجاح 𓆰،**"
USERNAME_SUCCESS = "**⪼ تم تغير معرف حسابك بنجاح 𓆰،**"
USERNAME_TAKEN = "** ⪼ هذا المعرف مستخدم  𓆰،**"
# ===============================================================
@bot.on(admin_cmd(pattern="a2c(?: |$)(.*)"))
async def _(event):
    event.pattern_match.group(1)
    if event.reply_to_msg_id:
        hmm = await event.get_reply_message()
        id_s = hmm.sender_id
    elif event.pattern_match.group(1):
        id_s = event.pattern_match.group(1)
    elif event.is_private:
        id_s = await event.get_input_chat()
    user_s = await event.client.get_entity(id_s)
    if user_s.last_name is None:
        sed_m = " "
    else:
        sed_m = user_s.last_name
    await event.client(
        functions.contacts.AddContactRequest(
            id=id_s,
            first_name=user_s.first_name,
            last_name=sed_m,
            phone="123456",
            add_phone_privacy_exception=True,
        )
    )
    star = await event.edit("**Added To Contacts SucessFully**")
    await asyncio.sleep(3)
    await star.delete()


@bot.on(admin_cmd(pattern="جلب صوره"))  # pylint:disable=E0602
async def _(event):
    if event.fwd_from:
        return
    reply_message = await event.get_reply_message()
    await event.edit("**⪼ جاري تنزيل صورة ملفي الشخصي  𓆰،**")
    if not os.path.isdir(Config.TMP_DOWNLOAD_DIRECTORY):  # pylint:disable=E0602
        os.makedirs(Config.TMP_DOWNLOAD_DIRECTORY)  # pylint:disable=E0602
    photo = None
    try:
        photo = await event.client.download_media(  # pylint:disable=E0602
            reply_message, Config.TMP_DOWNLOAD_DIRECTORY  # pylint:disable=E0602
        )
    except Exception as e:  # pylint:disable=C0103,W0703
        await event.edit(str(e))
    else:
        if photo:
            await event.edit("**⪼ جاري تحميل صورة ملفي الشخصي  𓆰،**")
            if photo.endswith((".mp4", ".MP4")):
                # https://t.me/tgbetachat/324694
                size = os.stat(photo).st_size
                if size > 2097152:
                    await event.edit("**⪼ يجب ان يكون الحجم اقل من 2 ميغا بايت 𓆰،**")
                    os.remove(photo)
                    return
                catpic = None
                catvideo = await event.client.upload_file(photo)
            else:
                catpic = await event.client.upload_file(photo)  # pylint:disable=E0602
                catvideo = None
            try:
                await event.client(
                    functions.photos.UploadProfilePhotoRequest(
                        file=catpic, video=catvideo, video_start_ts=0.01
                    )
                )
            except Exception as e:  # pylint:disable=C0103,W0703
                await event.edit(str(e))
            else:
                await event.edit("**⪼ تم تغير صورة حسابك بنجاح 𓆰،**")
    try:
        os.remove(photo)
    except Exception as e:  # pylint:disable=C0103,W0703
        logger.warn(str(e))  # pylint:


@bot.on(admin_cmd(outgoing=True, pattern=r"تهيئه"))
async def remove_profilepic(delpfp):
    """ امر حذف الصور - لحذ صوره واحد من حسابك او جميعها """
    group = delpfp.text[8:]
    if group == "الكل":
        lim = 0
    elif group.isdigit():
        lim = int(group)
    else:
        lim = 1
    pfplist = await delpfp.client(
        GetUserPhotosRequest(user_id=delpfp.sender_id, offset=0, max_id=0, limit=lim)
    )
    input_photos = [
        InputPhoto(
            id=sep.id,
            access_hash=sep.access_hash,
            file_reference=sep.file_reference,
        )
        for sep in pfplist.photos
    ]
    await delpfp.client(DeletePhotosRequest(id=input_photos))
    await delpfp.edit(f"**⪼ تم حذف ↩︎** {len(input_photos)} **من صور حسابك ༗.**")


@bot.on(admin_cmd(pattern="كروباتي$"))
async def _(event):
    if event.fwd_from:
        return
    result = await bot(GetAdminedPublicChannelsRequest())
    output_str = ""
    for channel_obj in result.chats:
        output_str += f"**⪼ كروبك ↩︎** {channel_obj.title} @{channel_obj.username} .\n"
    await event.edit(output_str)


CMD_HELP.update(
    {
        "الحساب": ".a2c\
\nالشـرح •• يضيف الشخص (بالرد او بالمعرف) الى جهات الاتصال برقم وهمي.\
\n\n.جلب صوره\
\nالشـرح •• بالرد ع الصوره لوضعها افاتار حسابك.\
\n\n.تهيئه / .تهيئه العدد/الكل\
\nالشـرح •• مسـح كل صور حسابك.\
\n\n.كروباتي\
\nالشـرح •• لعــرض كل قنواتك وكروباتك \
"
    }
)
