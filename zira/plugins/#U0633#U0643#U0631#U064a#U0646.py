"""
`Credits` @amnd33p
from ..helpers.utils import _format
Modified by @Mido
"""

import io
import traceback
from datetime import datetime

from validators.url import url

from . import zedub

from ..Config import Config
from ..core.managers import edit_or_reply
from . import reply_id
from zira.helpers.utils.http import aget, apost

plugin_category = "العروض"


@zedub.zed_cmd(
    pattern=r"(سكرين|ss) ([\s\S]*)",
    command=("سكرين", plugin_category),
    info={
        "header": "لـ اخذ لقطـة شاشـه لـ المواقـع",
        "الاستخـدام": "{tr}سكرين + رابـط",
        "مثــال": "{tr}سكرين https://github.com",
    },
)
async def _(event):
    "لـ اخذ لقطـة شاشـه لـ المواقـع"
    zzevent = await edit_or_reply(event, "**- جـارِ اخـذ لقطـة شاشـه للصفحـه...**")
    start = datetime.now()
    try:
        cmd = event.pattern_match.group(1)
        input_str = event.pattern_match.group(2)
        rmsg = await event.get_reply_message()
        if not input_str and rmsg:
            input_str = rmsg.text
        if not input_str:
            return await zzevent.edit("**- قـم بادخــال رابـط مع الامـر او بالــرد ع رابـط ...**")
        if cmd == "سكرين":
            if not url(input_str):
                input_str = f"http://{input_str}"
            if not url(input_str):
                return await zzevent.edit("**- عـذراً .. الرابـط المدخـل ليس رابـط مدعـوم ؟!**")
        else:
            input_str = f"https://www.google.com/search?q={input_str}"
        resp = await aget(f"https://image.thum.io/get/width/1200/{input_str}")
        if resp.status_code != 200:
            return await zzevent.edit("**- فشل اخذ لقطة الشاشة، جرّب تاني**")
        im_png = resp.content
        message_id = await reply_id(event)
        end = datetime.now()
        ms = (end - start).seconds
        hmm = f"**⎉╎المـوقع : **{input_str} \n**⎉╎ الوقت المستغـرق : {ms} ثانيـه**\n**⎉╎تم اخـذ لقطـة شاشـه .. بنجـاح ✓**"
        await zzevent.delete()
        with io.BytesIO(im_png) as out_file:
            out_file.name = f"{input_str}.PNG"
            await event.client.send_file(
                event.chat_id,
                out_file,
                caption=hmm,
                force_document=True,
                reply_to=message_id,
                allow_cache=False,
                silent=True,
            )
    except Exception:
        await zzevent.edit(f"`{traceback.format_exc()}`")


@zedub.zed_cmd(
    pattern=r"لقطه ([\s\S]*)",
    command=("لقطه", plugin_category),
    info={
        "header": "لـ اخذ لقطـة شاشـه لـ المواقـع",
        "الوصـف": "For functioning of this command you need to set SCREEN_SHOT_LAYER_ACCESS_KEY var",
        "الاستخـدام": "{tr}لقطه + رابـط",
        "مثــال": "{tr}لقطه https://github.com",
    },
)
async def _(event):
    "لـ اخذ لقطـة شاشـه لـ المواقـع"
    start = datetime.now()
    message_id = await reply_id(event)
    if Config.SCREEN_SHOT_LAYER_ACCESS_KEY is None:
        return await edit_or_reply(
            event,
            "`Need to get an API key from https://screenshotlayer.com/product and need to set it SCREEN_SHOT_LAYER_ACCESS_KEY !`",
        )
    zzevent = await edit_or_reply(event, "**- جـارِ اخـذ لقطـة شاشـه للصفحـه...**")
    sample_url = "https://api.screenshotlayer.com/api/capture?access_key={}&url={}&fullpage={}&viewport={}&format={}&force={}"
    input_str = event.pattern_match.group(1)
    inputstr = input_str
    caturl = url(inputstr)
    if not caturl:
        inputstr = f"http://{input_str}"
        caturl = url(inputstr)
    if not caturl:
        return await zzevent.edit("**- عـذراً .. الرابـط المدخـل ليس رابـط مدعـوم ؟!**")
    response_api = await aget(
        sample_url.format(
            Config.SCREEN_SHOT_LAYER_ACCESS_KEY, inputstr, "1", "2560x1440", "PNG", "1"
        )
    )
    # https://stackoverflow.com/a/23718458/4723940
    contentType = response_api.headers["content-type"]
    end = datetime.now()
    ms = (end - start).seconds
    hmm = f"**⎉╎المـوقع : **{input_str} \n**⎉╎ الوقت المستغـرق : {ms} ثانيـه**\n**⎉╎تم اخـذ لقطـة شاشـه .. بنجـاح ✓**"
    if "image" in contentType:
        with io.BytesIO(response_api.content) as screenshot_image:
            screenshot_image.name = "screencapture.png"
            try:
                await event.client.send_file(
                    event.chat_id,
                    screenshot_image,
                    caption=hmm,
                    force_document=True,
                    reply_to=message_id,
                )
                await zzevent.delete()
            except Exception as e:
                await zzevent.edit(str(e))
    else:
        await zzevent.edit(f"`{response_api.text}`")
