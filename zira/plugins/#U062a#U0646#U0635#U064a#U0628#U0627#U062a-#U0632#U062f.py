# Mido ®
# Ported from ZED (تنصيبات.py).
# Commands: .الغاء اضافه

from . import zedub

from ..core.managers import edit_delete, edit_or_reply
from ..helpers.utils import reply_id

plugin_category = "الادوات"

from . import CMD_LIST
from ..utils import remove_plugin
from . import SUDO_LIST
from . import CMD_HELP
from . import TMP_DOWNLOAD_DIRECTORY
from ..Config import Config

#ZedThon

import asyncio
import os
from datetime import datetime
from pathlib import Path

DELETE_TIMEOUT = 5
thumb_image_path = os.path.join(Config.TMP_DOWNLOAD_DIRECTORY, "thumb_image.jpg")

@zedub.zed_cmd(
    pattern=r"الغاء اضافه (.*)",
    command=("الغاء اضافه", plugin_category),
    info={"header": "لـ الغاء اضافه", "الاستخـدام": "{tr}الغاء اضافه"},
)
async def unload(event):
    if event.fwd_from:
        return
    shortname = event.pattern_match.group(1)
    path = Path(f"zira/plugins/{shortname}.py")
    if not os.path.exists(path):
        return await edit_delete(
            event, f"There is no plugin with path {path} to uninstall it"
        )
    os.remove(path)
    if shortname in CMD_LIST:
        CMD_LIST.pop(shortname)
    if shortname in SUDO_LIST:
        SUDO_LIST.pop(shortname)
    if shortname in CMD_HELP:
        CMD_HELP.pop(shortname)
    try:
        remove_plugin(shortname)
        await edit_or_reply(event, f"**تـم الغـاء اضـافة الملـف** {shortname}")
    except Exception as e:
        await edit_or_reply(event, f"**تـم الغـاء اضـافة** {shortname}\n{str(e)}")

