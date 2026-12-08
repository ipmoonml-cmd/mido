# Mido - كورونا (COVID-19 stats)
# Source (read-only): ZED userbot/plugins/كورونا.py
# Mido adaptations:
#   - `covid` is imported lazily inside the handler: a missing library or an
#     unreachable data source can never break plugin loading; the command
#     replies with a clear Arabic message instead. (covid 3.0.0 IS installed
#     in the local venv, but the lazy import keeps deploys without it safe.)
#   - The India-states fallback used ZED's `covidindia()` helper from
#     userbot/helpers/functions.py (mohfw.gov.in JSON); it is inlined here
#     and matches on the entry's `state_name` directly.
#   - Output branding changed from ZEDTHON to Mido; data fields unchanged.

import requests

from . import zedub
from ..core.managers import edit_delete, edit_or_reply

plugin_category = "الادوات"


async def _covidindia(state):
    """Indian state COVID data from mohfw.gov.in (ZED helper, inlined)."""
    url = "https://www.mohfw.gov.in/data/datanew.json"
    try:
        req = requests.get(url, timeout=30).json()
    except Exception:
        return None
    wanted = (state or "").strip().lower()
    for entry in req:
        if str(entry.get("state_name", "")).strip().lower() == wanted:
            return entry
    return None


@zedub.zed_cmd(
    pattern=r"كورونا(?: |$)(.*)",
    command=("كورونا", plugin_category),
    info={
        "header": "لـ عرض معلومات فايروس كورونا لدولة او ولاية هندية",
        "الاسـتخـدام": ["{tr}كورونا <اسم الدولة>", "{tr}كورونا <اسم الولاية>"],
        "مثــال": "{tr}كورونا Egypt",
    },
)
async def corona(event):
    if event.pattern_match.group(1):
        country = (event.pattern_match.group(1)).title()
    else:
        country = "World"
    catevent = await edit_or_reply(event, "**⌔∮ جاري جمع المعلومات. **")
    try:
        from covid import Covid
    except ImportError:
        return await catevent.edit(
            "**⌔∮ مكتبة `covid` غير مثبتة ؟!**\n"
            "**- ثبّتها بـ:** `pip install covid`"
        )
    try:
        covid = Covid(source="worldometers")
        country_data = covid.get_status_by_country_name(country)
    except ValueError:
        country_data = ""
    except Exception as e:  # noqa: BLE001 - source site down, don't crash
        return await catevent.edit(
            "**⌔∮ تعذر جلب بيانات كورونا الآن ؟!**\n"
            "**- تحقق من الاتصال وحاول مجدداً**\n"
            f"`{e}`"
        )
    if country_data:
        hmm1 = country_data["confirmed"] + country_data["new_cases"]
        hmm2 = country_data["deaths"] + country_data["new_deaths"]
        data = ""
        data += f"\n⌔∮ الاصابات المؤكده : <code>{hmm1}</code>"
        data += f"\n⌔∮ الاصابات المشبوهه : <code>{country_data['active']}</code>"
        data += f"\n⌔∮ الوفيات : <code>{hmm2}</code>"
        data += f"\n⌔∮ الحرجه : <code>{country_data['critical']}</code>"
        data += f"\n⌔∮ حالات الشفاء : <code>{country_data['recovered']}</code>"
        data += f"\n⌔∮ اجمالي الاختبارات : <code>{country_data['total_tests']}</code>"
        data += f"\n⌔∮ الاصابات الجديده : <code>{country_data['new_cases']}</code>"
        data += f"\n⌔∮ الوفيات الجديده : <code>{country_data['new_deaths']}</code>"
        data += "𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻"
        await catevent.edit(
            "<b>𓆩 Mido 𝑪𝑶𝑹𝑶𝑵𝑨 𝑰𝑵𝑭𝑶 𓆪\n𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n ⌔∮ معلومات فايروس كورونا في - {} :\n{}</b>".format(
                country, data
            ),
            parse_mode="html",
        )
    else:
        data = await _covidindia(country)
        if data:
            cat1 = int(data["new_positive"]) - int(data["positive"])
            cat2 = int(data["new_death"]) - int(data["death"])
            cat3 = int(data["new_cured"]) - int(data["cured"])
            result = f"<b>𓆩 Mido 𝑪𝑶𝑹𝑶𝑵𝑨 𝑰𝑵𝑭𝑶 𓆪\n𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻\n ⌔∮ معلونات فايروس كورونا في - {data['state_name']} :\
                \n⌔∮ الاصابات المؤكده : <code>{data['new_positive']}</code>\
                \n⌔∮ الاصابات المشبوهه : <code>{data['new_active']}</code>\
                \n⌔∮ الوفيات : <code>{data['new_death']}</code>\
                \n⌔∮ حالات الشفاء : <code>{data['new_cured']}</code>\
                \n⌔∮ اجمالي الاختبارات  : <code>{cat1}</code>\
                \n⌔∮ الحالات الجديده : <code>{cat2}</code>\
                \n⌔∮ الوفيات الجديده : <code>{cat3}</code> </b>\n 𓍹ⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧⵧ𓍻"
            await catevent.edit(result, parse_mode="html")
        else:
            await edit_delete(
                catevent,
                "**⌔∮ معلومات فايروس كورونا في - {} غير متوفره !**".format(country),
                5,
            )
