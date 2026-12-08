# Mido ®
# Ported from ZED (تلكراف.py) — Latin aliases .tgm / .tgt only.
# Mido's تلكراف.py pattern covers the Arabic forms (تلكراف ميديا/نص, ت/ك + m/t)
# but NOT the Latin .tgm/.tgt it documents in its usage list.
# Body adapted from ZED's handler (same group indices: 1 = m/t, 2 = optional title).

import os
from datetime import datetime

from PIL import Image
from telegraph import Telegraph, exceptions, upload_file

from . import zedub

from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from . import BOTLOG_CHATID, mention

plugin_category = "الخدمات"

telegraph = Telegraph()
r = telegraph.create_account(short_name=Config.TELEGRAPH_SHORT_NAME)
auth_url = r["auth_url"]


def resize_image(image):
    im = Image.open(image)
    im.save(image, "PNG")


@zedub.zed_cmd(
    pattern=r"tg(m|t)(?:\s|$)([\s\S]*)",
    command=("tgm", plugin_category),
    info={
        "header": "To get telegraph link.",
        "الاستخـدام": ["{tr}tgm (بالرد على ميديا)", "{tr}tgt <عنوان اختياري> (بالرد على نص)"],
    },
)
async def _(event):
    if event.fwd_from:
        return
    ice = await edit_or_reply(event, "** ⪼ جاري المعالجه ༗...**")
    if not os.path.isdir(Config.TEMP_DIR):
        os.makedirs(Config.TEMP_DIR)
        await event.client.send_message(
            BOTLOG_CHATID,
            "**⌔∮ تم إنشاء حساب Telegraph جديد {} للدورة الحالية‌‌** \n**⌔∮ لا تعطي عنوان url هذا لأي شخص**".format(
                auth_url
            ),
        )
    optional_title = event.pattern_match.group(2)
    if event.reply_to_msg_id:
        start = datetime.now()
        r_message = await event.get_reply_message()
        input_str = event.pattern_match.group(1)
        if input_str in ["ميديا", "m"]:
            downloaded_file_name = await event.client.download_media(
                r_message, Config.TEMP_DIR
            )
            end = datetime.now()
            ms = (end - start).seconds
            await ice.edit(
                f"** ⪼ تم تحميل {downloaded_file_name} في وقت {ms} ثانيه.**"
            )
            if downloaded_file_name.endswith((".webp")):
                resize_image(downloaded_file_name)
            try:
                start = datetime.now()
                media_urls = upload_file(downloaded_file_name)
            except exceptions.TelegraphException as exc:
                await ice.edit("**⌔∮ خطا : **" + str(exc))
                os.remove(downloaded_file_name)
            else:
                end = datetime.now()
                ms_two = (end - start).seconds
                os.remove(downloaded_file_name)
                await ice.edit(
                    "**⌔∮ الرابط : **[اضغط هنا](https://telegra.ph{})\
                    \n**⌔∮ الوقت : **`{} ثانيه.` \n**⌔∮ تم التحميل بواسطه :** {}".format(
                        media_urls[0], (ms + ms_two), (mention)
                    ),
                    link_preview=True,
                )
        elif input_str in ["نص", "t"]:
            user_object = await event.client.get_entity(r_message.sender_id)
            title_of_page = user_object.first_name
            if optional_title:
                title_of_page = optional_title
            page_content = r_message.message
            if r_message.media:
                if page_content != "":
                    title_of_page = page_content
                downloaded_file_name = await event.client.download_media(
                    r_message, Config.TEMP_DIR
                )
                m_list = None
                with open(downloaded_file_name, "rb") as fd:
                    m_list = fd.readlines()
                for m in m_list:
                    page_content += m.decode("UTF-8") + "\n"
                os.remove(downloaded_file_name)
            page_content = page_content.replace("\n", "<br>")
            response = telegraph.create_page(title_of_page, html_content=page_content)
            end = datetime.now()
            ms = (end - start).seconds
            kimo = f"https://telegra.ph/{response['path']}"
            await ice.edit(
                f"**الرابط : ** [اضغط هنا]({kimo})\
                 \n**الوقت : **`{ms} ثانيه.`",
                link_preview=True,
            )
    else:
        await ice.edit(
            "قم بالرد على رسالة للحصول على رابط تللكراف دائم.",
        )
