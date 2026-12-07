import math
import os
import re
import time

import lottie
import urllib.request
import spamwatch as spam_watch
from validators.url import url

from .. import *
from ..Config import Config
from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply
from ..core.session import zedub
from ..helpers import *
from ..helpers.utils import _zedtools, _zedutils, _format, install_pip, reply_id
from ..sql_helper.globals import gvarstatus

# =================== CONSTANT ===================
bot = zedub
LOGS = logging.getLogger(__name__)
USERID = zedub.uid if Config.OWNER_ID == 0 else Config.OWNER_ID
ALIVE_NAME = Config.ALIVE_NAME or "Mido"


thumb_image_path = os.path.join(Config.TMP_DOWNLOAD_DIRECTORY, "thumb_image.jpg")

# mention user
mention = f"[{ALIVE_NAME}](tg://user?id={USERID})"
hmention = f"<a href = tg://user?id={USERID}>{ALIVE_NAME}</a>"

PMMENU = "pmpermit_menu" not in Config.NO_LOAD


class _BoundedCache(dict):
    """dict with a size cap (FIFO eviction) so global caches can't grow forever."""

    def __init__(self, maxsize=500, *args, **kwargs):
        self._maxsize = maxsize
        super().__init__(*args, **kwargs)

    def __setitem__(self, key, value):
        if key not in self and len(self) >= self._maxsize:
            self.pop(next(iter(self)))
        super().__setitem__(key, value)

    def update(self, *args, **kwargs):
        for key, value in dict(*args, **kwargs).items():
            self[key] = value

    def setdefault(self, key, default=None):
        if key not in self:
            self[key] = default
        return self[key]


class _BoundedList(list):
    """list with a size cap (drops the oldest item) so globals can't grow forever."""

    def __init__(self, maxsize=500, *args, **kwargs):
        self._maxsize = maxsize
        super().__init__(*args, **kwargs)

    def append(self, item):
        if len(self) >= self._maxsize:
            del self[0]
        super().append(item)


# Bound the module-level caches: PM traffic is unbounded over the bot's
# lifetime, and a plain dict/list here would grow until the process dies.
PM_START = _BoundedList()
PMMESSAGE_CACHE = _BoundedCache()

# Gdrive
TMP_DOWNLOAD_DIRECTORY = Config.TMP_DOWNLOAD_DIRECTORY

# spamwatch support
if Config.SPAMWATCH_API:
    token = Config.SPAMWATCH_API
    spamwatch = spam_watch.Client(token)
else:
    spamwatch = None


# ================================================

if not os.path.isdir(Config.TMP_DOWNLOAD_DIRECTORY):
    os.makedirs(Config.TMP_DOWNLOAD_DIRECTORY)


# thumb image
if Config.THUMB_IMAGE is not None:
    check = url(Config.THUMB_IMAGE)
    if check:
        try:
            with open(thumb_image_path, "wb") as f:
                f.write(urllib.request.urlopen(Config.THUMB_IMAGE).read())
        except Exception as e:
            LOGS.info(str(e))


def set_key(dictionary, key, value):
    if key not in dictionary:
        dictionary[key] = value
    elif isinstance(dictionary[key], list):
        if value in dictionary[key]:
            return
        dictionary[key].append(value)
    else:
        dictionary[key] = [dictionary[key], value]


async def make_gif(event, reply, quality=None, fps=None):
    fps = fps or 1
    quality = quality or 256
    result_p = os.path.join("temp", "animation.gif")
    animation = lottie.parsers.tgs.parse_tgs(reply)
    with open(result_p, "wb") as result:
        await _zedutils.run_sync(
            lottie.exporters.gif.export_gif, animation, result, quality, fps
        )
    return result_p
