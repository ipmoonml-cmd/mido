# Mido - Heroku manager (merged from ZED + ZThon)
# Sources (read-only):
#   ZED:   userbot/plugins/هيروكو.py   (Arabic set/get/del var + English set/get/del var
#                                        + .استخدامي + .الدخول + .م24)
#   ZThon: zira/plugins/هيروكو.py     (same var commands + .اسستخدامي (typo alias)
#                                        + .سجل التنصيب / .السجلات)
# Merged here so every distinct pattern from both upstreams works in Mido.
# Mido adaptations:
#   - heroku3 is imported lazily inside helpers: a missing library, a missing
#     HEROKU_API_KEY / HEROKU_APP_NAME, or an unreachable Heroku API can never
#     break plugin loading; the command just replies with a clear Arabic message.
#   - Config has no HEROKU_* attributes in Mido, so credentials are read with
#     getattr(Config, ...) falling back to os.environ.
#   - Upstream prettyjson() called getsubitems()/indentitems() which are defined
#     in NEITHER upstream tree (NameError at runtime when listing all vars);
#     replaced with json.dumps().
#   - Listing ALL vars masks secret-looking values (TOKEN/KEY/SECRET/PASSWORD/
#     SESSION/HASH) instead of dumping live credentials into the chat.

import asyncio
import json
import math
import os
import tempfile

import requests
import urllib3

from . import zedub
from ..Config import Config
from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply

plugin_category = "الادوات"
LOGS = logging.getLogger(__name__)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HEROKU_API_URL = "https://api.heroku.com"

# Keys whose values must never be dumped in full when listing all vars.
_SECRET_HINTS = ("TOKEN", "KEY", "SECRET", "PASSWORD", "SESSION", "HASH")

Heroku_cmd = (
    "𓆰 Mido - هيـروكو الفـارات 𓆪\n"
    "**⌔∮ قائـمه اوامر هيروكو :** \n"
    "⪼ `.ضع فار` + الفار + المتغير\n"
    "⪼ `.جلب فار` + الفار لعرض ما في المتغير \n"
    "⪼ `.حذف فار` + الفار لحذف الفار \n"
    "⪼ `.set var` / `.get var` / `.del var` (نفس الاوامر بالانجليزي)\n"
    "⪼ `.استخدامي` لـ عرض ساعات الاستخدام المتبقية\n"
    "⪼ `.الدخول` لـ عرض آخر 100 سطر من سجلات هيروكو\n"
)


def _heroku_credentials():
    """Heroku credentials from Config (if defined) or environment."""
    api_key = getattr(Config, "HEROKU_API_KEY", None) or os.environ.get(
        "HEROKU_API_KEY"
    )
    app_name = getattr(Config, "HEROKU_APP_NAME", None) or os.environ.get(
        "HEROKU_APP_NAME"
    )
    return api_key, app_name


def _heroku_client():
    """Lazily build a heroku3 client; None if the lib/key is unavailable."""
    try:
        import heroku3
    except ImportError:
        LOGS.warning("heroku3 is not installed; Heroku commands are unavailable")
        return None
    api_key, _ = _heroku_credentials()
    if not api_key:
        return None
    try:
        return heroku3.from_key(api_key)
    except Exception as e:  # noqa: BLE001 - Heroku must never break loading
        LOGS.warning("Heroku client init failed: %s", e)
        return None


async def _get_app(event):
    """Return (client, app) or (None, None) after telling the user why."""
    api_key, app_name = _heroku_credentials()
    if not api_key or not app_name:
        await edit_delete(
            event,
            "**- عــذراً .. لـديك خطـأ بالـفـارات**\n"
            "**- اذهـب الـى حسـابك هيـروكو ثم اعدادات التطبيـق ثم الفـارات "
            "وقـم بالتـأكـد من الفـارات التـاليـه :**\n\n"
            "`HEROKU_API_KEY`\n`HEROKU_APP_NAME`",
        )
        return None, None
    client = _heroku_client()
    if client is None:
        await edit_delete(
            event,
            "**- تعذر الاتصال بهيروكو ؟!**\n"
            "**- تأكد من تثبيت مكتبة `heroku3` ومن صحة `HEROKU_API_KEY`**",
        )
        return None, None
    try:
        app = client.app(app_name)
    except Exception as e:  # noqa: BLE001 - report Heroku errors, don't crash
        LOGS.warning("Heroku app lookup failed: %s", e)
        await edit_delete(
            event,
            f"**- تعذر الوصول لتطبيق هيروكو `{app_name}` ؟!**\n"
            f"**- تأكد من اسم التطبيق والمفتاح .. الخطأ:** `{e}`",
        )
        return None, None
    return client, app


def _mask_vars(var_dict):
    """Mask secret-looking values when dumping the whole config."""
    masked = {}
    for key, value in var_dict.items():
        if any(hint in key.upper() for hint in _SECRET_HINTS):
            masked[key] = "••••••••"
        else:
            masked[key] = value
    return masked


async def _manage_vars(event, action, raw_arg):
    """Shared implementation for (set/get/del) var and (ضع/جلب/حذف) فار.

    action is one of "get" / "set" / "del" (already normalized from Arabic).
    """
    _, app = await _get_app(event)
    if app is None:
        return
    try:
        heroku_var = app.config()
    except Exception as e:  # noqa: BLE001
        LOGS.warning("Heroku config() failed: %s", e)
        return await edit_delete(
            event, f"**- تعذر جلب فارات هيروكو ؟!**\n`{e}`"
        )
    if action == "get":
        msg = await edit_or_reply(event, "**⌔∮ جاري الحصول على المعلومات. **")
        await asyncio.sleep(1.0)
        try:
            variable = raw_arg.split()[0]
        except IndexError:
            # No var name: dump the whole config (secrets masked).
            try:
                configs = json.dumps(
                    _mask_vars(heroku_var.to_dict()), indent=2, ensure_ascii=False
                )
            except Exception as e:  # noqa: BLE001
                return await msg.edit(f"**- تعذر عرض الفارات ؟!**\n`{e}`")
            if len(configs) >= 4096:
                tmpdir = getattr(Config, "TMP_DOWNLOAD_DIRECTORY", "downloads")
                os.makedirs(tmpdir, exist_ok=True)
                fd, path = tempfile.mkstemp(
                    suffix=".json", prefix="heroku-configs-", dir=tmpdir
                )
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as fp:
                        fp.write(configs)
                    await event.client.send_file(
                        event.chat_id,
                        path,
                        reply_to=event.id,
                        caption="`Output too large, sending it as a file`",
                    )
                finally:
                    try:
                        os.remove(path)
                    except OSError:
                        pass
                return
            return await msg.edit(
                "`[HEROKU]` ConfigVars:\n\n"
                "================================\n"
                f"```{configs}```\n"
                "================================"
            )
        if variable in heroku_var:
            return await msg.edit(
                "𓆩 Mido - 𝑮𝑶𝑵𝑭𝑰𝑮 𝑽𝑨𝑹𝑺 𓆪\n"
                f"\n**⌔∮** `{variable} = {heroku_var[variable]}` .\n"
            )
        return await msg.edit(
            "𓆩 Mido - 𝑮𝑶𝑵𝑭𝑰𝑮 𝑽𝑨𝑹𝑺 𓆪\n"
            f"\n**⌔∮ خطا :**\n-> {variable} غيـر موجود. "
        )
    if action == "set":
        variable = "".join(event.text.split(maxsplit=2)[2:])
        msg = await edit_or_reply(event, "**⌔∮ جاري اعداد المعلومات**")
        if not variable:
            return await msg.edit("**⌔∮ .ضع فار `<اسم الفار> <القيمه>`**")
        value = "".join(variable.split(maxsplit=1)[1:])
        variable = "".join(variable.split(maxsplit=1)[0])
        if not value:
            return await msg.edit("**⌔∮ .ضع فار `<اسم الفار> <القيمه>`**")
        await asyncio.sleep(1.5)
        if variable in heroku_var:
            await msg.edit(
                "**⌔∮ تم تغيـر** `{}` **:**\n **- المتغير :** `{}` \n"
                "**- يتم الان اعـادة تشغيـل البـوت يستغـرق الامر 2-1 دقيقـه ▬▭ ...**".format(
                    variable, value
                )
            )
        else:
            await msg.edit(
                "**⌔∮ تم اضافه** `{}` **:** \n**- المضاف اليه :** `{}` \n"
                "**يتم الان اعـادة تشغيـل البـوت يستغـرق الامر 2-1 دقيقـه ▬▭ ...**".format(
                    variable, value
                )
            )
        try:
            heroku_var[variable] = value
        except Exception as e:  # noqa: BLE001
            LOGS.warning("Heroku set var failed: %s", e)
            await msg.edit(f"**- تعذر حفظ الفار `{variable}` ؟!**\n`{e}`")
        return
    # action == "del"
    msg = await edit_or_reply(
        event, "**⌔∮جـارِ الحصول على معلومات لحذف المتغير الفار ...**"
    )
    try:
        variable = raw_arg.split()[0]
    except IndexError:
        return await msg.edit("**⌔∮ يرجى تحديد `اسم الفار` الذي تريد حذفه...**")
    await asyncio.sleep(1.5)
    if variable not in heroku_var:
        return await msg.edit(f"⌔∮ `{variable}`**  غير موجود**")
    await msg.edit(
        f"**⌔∮** `{variable}`  **تم حذفه بنجاح. \n"
        "**يتم الان اعـادة تشغيـل البـوت يستغـرق الامر 2-1 دقيقـه ▬▭ ...**"
    )
    try:
        del heroku_var[variable]
    except Exception as e:  # noqa: BLE001
        LOGS.warning("Heroku del var failed: %s", e)
        await msg.edit(f"**- تعذر حذف الفار `{variable}` ؟!**\n`{e}`")


@zedub.zed_cmd(
    pattern="(set|get|del) var ([\\s\\S]*)",
    command=("var", plugin_category),
    info={
        "header": "To manage heroku vars.",
        "flags": {
            "set": "To set new var in heroku or modify the old var",
            "get": "To show the already existing var value.",
            "del": "To delete the existing value",
        },
        "الاسـتخـدام": [
            "{tr}set var <var name> <var value>",
            "{tr}get var <var name>",
            "{tr}del var <var name>",
        ],
        "مثــال": [
            "{tr}get var ALIVE_NAME",
        ],
    },
)
async def heroku_var_en(event):
    """Manage Heroku config vars (English commands)."""
    action = event.pattern_match.group(1)
    raw_arg = event.pattern_match.group(2) or ""
    await _manage_vars(event, action, raw_arg)


@zedub.zed_cmd(
    pattern="(ضع|جلب|حذف) فار ([\\s\\S]*)",
    command=("فار", plugin_category),
    info={
        "header": "لـ اضـافـة وتغييـر فـارات هيـروكـو لحســابك",
        "الاوامــر": {
            "ضع": "لـ وضـع قيمـه جديـده لـ فـار محـدد",
            "جلب": "لـ جلـب قيمـة فـار محـدد",
            "حذف": "لـ حـذف قيمـة فـار محـدد",
        },
        "الاسـتخـدام": [
            "{tr}ضع فار <اسم الفار> <القيمه>",
            "{tr}جلب فار <اسم الفار>",
            "{tr}حذف فار <اسم الفار>",
        ],
        "مثــال": [
            "{tr}جلب فار ALIVE_NAME",
        ],
    },
)
async def heroku_var_ar(event):
    """Manage Heroku config vars (Arabic commands)."""
    action = {"ضع": "set", "جلب": "get", "حذف": "del"}[
        event.pattern_match.group(1)
    ]
    raw_arg = event.pattern_match.group(2) or ""
    await _manage_vars(event, action, raw_arg)


@zedub.zed_cmd(
    pattern="(استخدامي|اسستخدامي)$",
    command=("استخدامي", plugin_category),
    info={
        "header": "لـ عـرض سـاعـات استخـدامك الكـليـه والمتبقيـه",
        "الاسـتخـدام": "{tr}استخدامي",
    },
)
async def dyno_usage(event):
    """Show Heroku dyno quota used / remaining."""
    api_key, app_name = _heroku_credentials()
    if not api_key or not app_name:
        return await edit_delete(
            event,
            "**- عــذراً .. لـديك خطـأ بالـفـارات**\n"
            "**- اذهـب الـى حسـابك هيـروكو ثم اعدادات التطبيـق ثم الفـارات "
            "وقـم بالتـأكـد من الفـارات التـاليـه :**\n\n"
            "`HEROKU_API_KEY` \n `HEROKU_APP_NAME`",
        )
    client = _heroku_client()
    if client is None:
        return await edit_delete(
            event,
            "**- تعذر الاتصال بهيروكو ؟!**\n"
            "**- تأكد من تثبيت مكتبة `heroku3` ومن صحة `HEROKU_API_KEY`**",
        )
    msg = await edit_or_reply(event, "**⌔∮ جاري المعـالجه..**")
    try:
        user_id = client.account().id
    except Exception as e:  # noqa: BLE001
        LOGS.warning("Heroku account() failed: %s", e)
        return await msg.edit(
            "**⌔∮ تعذر الوصول لحساب هيروكو ؟!**\n"
            "**- تأكد من صحة `HEROKU_API_KEY`**\n"
            f"`{e}`"
        )
    useragent = (
        "Mozilla/5.0 (Linux; Android 10; SM-G975F) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/80.0.3987.149 Mobile Safari/537.36"
    )
    headers = {
        "User-Agent": useragent,
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/vnd.heroku+json; version=3.account-quotas",
    }
    try:
        r = requests.get(
            HEROKU_API_URL + f"/accounts/{user_id}/actions/get-quota",
            headers=headers,
            timeout=30,
        )
    except Exception as e:  # noqa: BLE001
        LOGS.warning("Heroku quota request failed: %s", e)
        return await msg.edit(
            "**⌔∮ تعذر الوصول لهيروكو ؟!**\n**- تحقق من الاتصال وحاول مجدداً**\n"
            f"`{e}`"
        )
    if r.status_code != 200:
        return await msg.edit(
            "⌔∮ خطا:** شي سيء قد حدث **\n" f" ⌔∮ `{r.reason}`\n"
        )
    result = r.json()
    quota = result["account_quota"]
    quota_used = result["quota_used"]
    remaining_quota = quota - quota_used
    percentage = math.floor(remaining_quota / quota * 100)
    minutes_remaining = remaining_quota / 60
    hours = math.floor(minutes_remaining / 60)
    minutes = math.floor(minutes_remaining % 60)
    apps = result["apps"]
    try:
        apps[0]["quota_used"]
    except IndexError:
        app_quota_used = 0
        app_percentage = 0
    else:
        app_quota_used = apps[0]["quota_used"] / 60
        app_percentage = math.floor(apps[0]["quota_used"] * 100 / quota)
    app_hours = math.floor(app_quota_used / 60)
    app_minutes = math.floor(app_quota_used % 60)
    await asyncio.sleep(1.5)
    return await msg.edit(
        "𓆩 Mido - 𝑫𝒀𝑵𝑶 𝑼𝑺𝑨𝑮𝑬 𓆪\n"
        f"**⌔∮ اسم التطبيق في هيروكو :**\n"
        f"**    - معرف اشتراكك ⪼ {app_name}**"
        f"\n\n"
        f" **⌔∮ مدة اسـتخدامك للبوت : **\n"
        f"     -  `{app_hours}`**ساعه**  `{app_minutes}`**دقيقه**  "
        f"**⪼**  `{app_percentage}`**%**"
        "\n\n"
        " **⌔∮ الساعات المتبقيه لاستخدامك : **\n"
        f"     -  `{hours}`**ساعه**  `{minutes}`**دقيقه**  "
        f"**⪼**  `{percentage}`**%**"
    )


@zedub.zed_cmd(
    pattern="(الدخول|سجل التنصيب|السجلات)$",
    command=("الدخول", plugin_category),
    info={
        "header": "لـ جلـب آخـر 100 سطـر مـن سجـل تنصيبـك على هيروكو",
        "الاسـتخـدام": ["{tr}الدخول", "{tr}سجل التنصيب", "{tr}السجلات"],
    },
)
async def heroku_logs(event):
    """Get recent 100 lines of logs from Heroku."""
    _, app = await _get_app(event)
    if app is None:
        return
    try:
        data = app.get_log()
    except Exception as e:  # noqa: BLE001
        LOGS.warning("Heroku get_log() failed: %s", e)
        return await edit_delete(
            event,
            "**- تعذر جلب سجلات هيروكو ؟!**\n"
            "**- تأكد من صحة `HEROKU_API_KEY` و `HEROKU_APP_NAME`**\n"
            f"`{e}`",
        )
    await edit_or_reply(
        event, data, deflink=True, linktext="⌔︙ هـذه اخـر 100 سـطر في هيـروكو: **"
    )


@zedub.zed_cmd(
    pattern="م24$",
    command=("م24", plugin_category),
    info={
        "header": "لـ عرض قائمة اوامر هيروكو",
        "الاسـتخـدام": "{tr}م24",
    },
)
async def heroku_help(event):
    """Show the Heroku commands list."""
    await edit_or_reply(event, Heroku_cmd)
