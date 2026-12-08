# Mido ®
# Ported from ZED (بحث صور.py).
# Commands: .ذاتيه

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "الادوات"

from . import BOTLOG_CHATID

# image search for Zed
import os
import shutil

@zedub.zed_cmd(
    pattern=r"ذاتيه",
    command=("ذاتيه", plugin_category),
    info={"header": "لـ ذاتيه", "الاستخـدام": "{tr}ذاتيه"},
)
async def oho(event):
  if not event.is_reply:
    return await event.edit('**- ❝ ⌊بالـرد علـى صورة ذاتيـة التدميـر 𓆰...**')
  zzzzl1l = await event.get_reply_message()
  pic = await zzzzl1l.download_media()
  await zedub.send_file(BOTLOG_CHATID, pic, caption=f"""
**- ❝ ⌊تـم حفـظ الصـورة ذاتيـة التدمير بنجـاح ☑️ 🥳𓆰...**

  """)
  await event.delete()

