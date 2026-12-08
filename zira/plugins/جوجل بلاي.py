# Mido ®
# Ported from ZED (ZedThon) — جوجل بلاي.py
# Play Store scraper: .app / .متجر fetch app details by scraping
# play.google.com (requests + bs4/lxml). Upstream logic kept as-is;
# the old Play Store page classes it parses may no longer match
# (dead-service behavior NOT fixed).
# NOTE: upstream also had .تطبيق (inline @PremiumAppBot) and .فلم
# (inline @TGFilmBot) in this file — NOT ported: Mido already has
# .تطبيق (زلزال.py, APK via @apkdl_bot) and .فلم (فلم.py, JustWatch),
# same patterns, different behavior.

import bs4
import requests

from . import ALIVE_NAME, zedub
from ..core.managers import edit_or_reply

plugin_category = "البحث"

DEFAULTUSER = str(ALIVE_NAME) if ALIVE_NAME else "Mido"
Name = DEFAULTUSER


@zedub.zed_cmd(
    pattern="app (.*)",
    command=("app", plugin_category),
    info={
        "header": "جلب تفاصيل تطبيق من جوجل بلاي",
        "الاستخدام": "{tr}app + اسم التطبيق",
    },
)
async def apk(event):
    app_name = event.pattern_match.group(1)
    event = await edit_or_reply(event, "**⌔╎جـارِ البحث ؏ـن التطبيق ⇱...**")
    try:
        remove_space = app_name.split(" ")
        final_name = "+".join(remove_space)
        page = requests.get(
            "https://play.google.com/store/search?q=" + final_name + "&c=apps"
        )
        str(page.status_code)
        soup = bs4.BeautifulSoup(page.content, "lxml", from_encoding="utf-8")
        results = soup.findAll("div", "ZmHEEd")
        app_name = (
            results[0].findNext("div", "Vpfmgd").findNext("div", "WsMG1c nnK0zc").text
        )
        app_dev = results[0].findNext("div", "Vpfmgd").findNext("div", "KoLSrc").text
        app_dev_link = (
            "https://play.google.com"
            + results[0].findNext("div", "Vpfmgd").findNext("a", "mnKHRc")["href"]
        )
        app_rating = (
            results[0]
            .findNext("div", "Vpfmgd")
            .findNext("div", "pf5lIe")
            .find("div")["aria-label"]
        )
        app_link = (
            "https://play.google.com"
            + results[0]
            .findNext("div", "Vpfmgd")
            .findNext("div", "vU6FJ p63iDd")
            .a["href"]
        )
        app_icon = (
            results[0]
            .findNext("div", "Vpfmgd")
            .findNext("div", "uzcko")
            .img["data-src"]
        )
        app_details = "<a href='" + app_icon + "'>📲&#8203;</a>"
        app_details += "<b>𓆰 " + app_name + " 𓆪</b>"
        app_details += (
            "\n\n<code>⌔╎المطور :</code> <a href='"
            + app_dev_link
            + "'>"
            + app_dev
            + "</a>"
        )
        app_details += "\n<code>⌔╎تقييم التطبيق :</code> " + app_rating.replace(
            "صـنفت ", "⭐ "
        ).replace(" out of ", "/").replace(" الـنجوم", "", 1).replace(
            " الـنجوم", "⭐ "
        ).replace(
            "خـمس", "5"
        )
        app_details += (
            "\n<code>⌔╎للتفاصيـل :</code> <a href='"
            + app_link
            + "'>لتحميلها من سوق بلي</a>"
        )
        app_details += f"\n\n    𓍹 {Name} 𓍻"
        await event.edit(app_details, link_preview=True, parse_mode="HTML")
    except IndexError:
        await event.edit("** لم يتم العثور على نتائج البحث يرجى وضع اسم تطبيق متوفر ❕**")
    except Exception as err:
        await event.edit("Exception Occured:- " + str(err))


@zedub.zed_cmd(
    pattern="متجر (.*)",
    command=("متجر", plugin_category),
    info={
        "header": "جلب تفاصيل تطبيق من جوجل بلاي",
        "الاستخدام": "{tr}متجر + اسم التطبيق",
    },
)
async def apkr(event):
    app_name = event.pattern_match.group(1)
    event = await edit_or_reply(event, "**╮ جـارِي البحـث ؏ــن التطبيـٓق... 📲╰**")
    try:
        remove_space = app_name.split(" ")
        final_name = "+".join(remove_space)
        page = requests.get(
            "https://play.google.com/store/search?q=" + final_name + "&c=apps"
        )
        str(page.status_code)
        soup = bs4.BeautifulSoup(page.content, "lxml", from_encoding="utf-8")
        results = soup.findAll("div", "ZmHEEd")
        app_name = (
            results[0].findNext("div", "Vpfmgd").findNext("div", "WsMG1c nnK0zc").text
        )
        app_dev = results[0].findNext("div", "Vpfmgd").findNext("div", "KoLSrc").text
        app_dev_link = (
            "https://play.google.com"
            + results[0].findNext("div", "Vpfmgd").findNext("a", "mnKHRc")["href"]
        )
        app_rating = (
            results[0]
            .findNext("div", "Vpfmgd")
            .findNext("div", "pf5lIe")
            .find("div")["aria-label"]
        )
        app_link = (
            "https://play.google.com"
            + results[0]
            .findNext("div", "Vpfmgd")
            .findNext("div", "vU6FJ p63iDd")
            .a["href"]
        )
        app_icon = (
            results[0]
            .findNext("div", "Vpfmgd")
            .findNext("div", "uzcko")
            .img["data-src"]
        )
        app_details = "<a href='" + app_icon + "'>📲&#8203;</a>"
        app_details += " <b>" + app_name + "</b>"
        app_details += (
            "\n\n<code>⌔╎المطور :</code> <a href='"
            + app_dev_link
            + "'>"
            + app_dev
            + "</a>"
        )
        app_details += "\n<code>⌔╎تقييم التطبيق :</code> " + app_rating.replace(
            "التصنيف ", "⭐ "
        ).replace(" out of ", "/").replace(" النجوم", "", 1).replace(
            " النجوم", "⭐ "
        ).replace(
            "خمس", "5"
        )
        app_details += (
            "\n<code>⌔╎للتفاصيـل :</code> <a href='"
            + app_link
            + "'>رابـط التطبيـق ع جوجل بـلاي</a>"
        )
        app_details += "\n\n<b>زلــزال الهيبــه : </b> <a href='https://t.me/zzzzl1l'>لــ الاستفسـار</a>"
        app_details += "\n\n===> 𝙕𝞝𝘿𝙏𝙃𝙊𝙉 - @ZedThon ® <==="
        await event.edit(app_details, link_preview=True, parse_mode="HTML")
    except IndexError:
        await event.edit("**عـذراً .. لا يـوجد نتائـج اكتـب الاسـم الصحيـح للتطبيـق وعـاود البحث مـرة اخـرى**")
    except Exception as err:
        await event.edit("Exception Occured:- " + str(err))
