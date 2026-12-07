# Mido ®
# Ported from Zed-Thon (تشفير.py).
# Commands: .ترميز <text> (md5/sha1/sha256/sha512) | .تشفير en/de <text|reply>
# Adapted: hashlib in-memory instead of writing hashdis.txt + calling
# md5sum/sha1sum/... subprocesses; Mido's media_type / Config.TEMP_DIR.

import base64
import hashlib
import os

from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..helpers.tools import media_type
from . import zedub

plugin_category = "الادوات"


@zedub.zed_cmd(
    pattern=r"ترميز (.*)",
    command=("ترميز", plugin_category),
    info={
        "header": "لـ حسـاب بصمـات MD5 / SHA1 / SHA256 / SHA512 للنـص",
        "الاستخـدام": "{tr}ترميز + النص",
    },
)
async def gethash(hash_q):
    if hash_q.fwd_from:
        return
    hashtxt_ = "".join(hash_q.text.split(maxsplit=1)[1:])
    data = hashtxt_.encode("utf-8")
    md5 = hashlib.md5(data).hexdigest()
    sha1 = hashlib.sha1(data).hexdigest()
    sha256 = hashlib.sha256(data).hexdigest()
    sha512 = hashlib.sha512(data).hexdigest()
    ans = (
        f"**Text : **\n`{hashtxt_}`\n\n"
        f"**MD5 : **\n`{md5}`\n\n"
        f"**SHA1 : **\n`{sha1}`\n\n"
        f"**SHA256 : **\n`{sha256}`\n\n"
        f"**SHA512 : **\n`{sha512}`"
    )
    await edit_or_reply(hash_q, ans)


@zedub.zed_cmd(
    pattern=r"تشفير (en|de) ?(.*)",
    command=("تشفير", plugin_category),
    info={
        "header": "لـ تشفيـر / فـك تشفيـر base64 للنـص او الميديـا",
        "الاستخـدام": "{tr}تشفير en + النص | {tr}تشفير de + النص المشفر",
    },
)
async def endecrypt(event):
    if event.fwd_from:
        return
    string = "".join(event.text.split(maxsplit=2)[2:])
    catevent = event
    if event.pattern_match.group(1) == "en":
        if string:
            result = base64.b64encode(bytes(string, "utf-8")).decode("utf-8")
            result = f"Shhh! It's Encoded : \n`{result}`"
        else:
            reply = await event.get_reply_message()
            if not reply:
                return await edit_delete(event, "`What should i encode`")
            mediatype = media_type(reply)
            if mediatype is None:
                result = base64.b64encode(bytes(reply.text, "utf-8")).decode("utf-8")
                result = f"**Shhh! It's Encoded : **\n`{result}`"
            else:
                catevent = await edit_or_reply(event, "`Encoding ...`")
                downloaded_file_name = await event.client.download_media(
                    reply,
                    Config.TEMP_DIR,
                )
                with open(downloaded_file_name, "rb") as image_file:
                    result = base64.b64encode(image_file.read()).decode("utf-8")
                os.remove(downloaded_file_name)
        await edit_or_reply(
            catevent, result, file_name="encodedfile.txt", caption="It's Encoded"
        )
    else:
        try:
            lething = str(
                base64.b64decode(
                    bytes(event.pattern_match.group(2), "utf-8"), validate=True
                )
            )[2:]
        except Exception:
            return await edit_delete(event, "`Invalid base64 input`")
        await edit_or_reply(event, "Decoded: `" + lething[:-1] + "`")
