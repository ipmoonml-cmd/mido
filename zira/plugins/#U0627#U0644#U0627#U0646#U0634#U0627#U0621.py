from telethon.tl import functions

from .. import zedub
from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..sql_helper.globals import gvarstatus
from ..utils.loggroups import (
    LOG_GROUP_SPECS,
    ensure_log_groups,
    log_group_configured,
    persist_log_group_vars,
)
from ..utils.tools import create_supergroup

plugin_category = "الادوات"


@zedub.zed_cmd(
    pattern=r"انشاء (كروب|خارق|قناه) ([\s\S]*)",
    command=("انشاء", plugin_category),
    info={
        "header": "لـ إنشـاء (كروب خارق/كروب/قناه) باستخـدام البـوت",
        "امر اضافي": {
            "خارق": "لـ إنشـاء مجمـوعـة خـارقـه",
            "كروب": "لـ إنشـاء مجمـوعـة",
            "قناه": "لـ إنشـاء قنـاة",
        },
        "الاستخـدام": "{tr}انشاء (خارق/كروب/قناه) + اسـم (القنـاة/الكـروب)",
        "مثــال": "{tr}انشاء قناه Mido",
    },
)
async def _(event):
    "لـ إنشـاء (كروب خارق/كروب/قناه) باستخـدام البـوت"
    type_of_group = event.pattern_match.group(1)
    group_name = event.pattern_match.group(2)
    if type_of_group == "قناه":
        descript = "**⎉╎هـذه القنـاة تم إنشائهـا بواسطـة .. Mido™**"
    else:
        descript = "**⎉╎هـذا المجمـوعـه تم إنشائهـا بواسطـة .. Mido™**"
    if type_of_group == "كروب":
        try:
            result = await event.client(
                functions.messages.CreateChatRequest(
                    users=[Config.TG_BOT_USERNAME],
                    # Not enough users (to create a chat, for example)
                    # Telegram, no longer allows creating a chat with ourselves
                    title=group_name,
                )
            )
            created_chat_id = result.chats[0].id
            result = await event.client(
                functions.messages.ExportChatInviteRequest(
                    peer=created_chat_id,
                )
            )
            await edit_or_reply(
                event, f"**⎉╎الكـروب `{group_name}` تم إنشـائه.. بنجـاح✓** \n**⎉╎الرابـط** {result.link}"
            )
        except Exception as e:
            await edit_delete(event, f"**- خطـأ :**\n{str(e)}")
    elif type_of_group == "قناه":
        try:
            r = await event.client(
                functions.channels.CreateChannelRequest(
                    title=group_name,
                    about=descript,
                    megagroup=False,
                )
            )
            created_chat_id = r.chats[0].id
            result = await event.client(
                functions.messages.ExportChatInviteRequest(
                    peer=created_chat_id,
                )
            )
            await edit_or_reply(
                event,
                f"**⎉╎القنـاة `{group_name}` تم انشائهـا .. بنجـاح✓** \n**⎉╎الرابـط** {result.link}",
            )
        except Exception as e:
            await edit_delete(event, f"**- خطـأ :**\n{e}")
    elif type_of_group == "خارق":
        answer = await create_supergroup(
            group_name, event.client, Config.TG_BOT_USERNAME, descript
        )
        if answer[0] != "error":
            await edit_or_reply(
                event,
                f"**⎉╎الكـروب الخـارق `{group_name}` تم إنشـائه.. بنجـاح✓** \n**⎉╎الرابـط** {answer[0].link}",
            )
        else:
            await edit_delete(event, f"**- خطـأ :**\n{answer[1]}")
    else:
        await edit_delete(event, "**- عـذراً .. قم باستخـدام الامـر بشكـل صحيـح ...**")


@zedub.zed_cmd(
    pattern="انشاء الجروبات$",
    command=("انشاء الجروبات", plugin_category),
    info={
        "header": "لـ إنشـاء جروبـات التخزين (السورس + الخاص) تلقائيـاً",
        "الاستخدام": "{tr}انشاء الجروبات",
    },
)
async def _(event):
    "لـ إنشـاء جروبات التخزين تلقائياً"
    missing = [var for var, _n, _d in LOG_GROUP_SPECS if not log_group_configured(var)]
    if not missing:
        text = "**⎉╎جروبات التخزين موجودة بالفعل ✓**\n"
        for var, name, _d in LOG_GROUP_SPECS:
            gid = getattr(Config, var, 0) or gvarstatus(var)
            text += f"\n**• {name}:** `{gid}`"
        return await edit_or_reply(event, text)
    await edit_or_reply(event, "**⎉╎جـارِ إنشـاء جروبات التخزين ...**")
    created = await ensure_log_groups(event.client)
    if not created:
        return await edit_delete(event, "**- ما قدرتش أنشئ الجروبات .. شوف اللوج**")
    names = {var: name for var, name, _d in LOG_GROUP_SPECS}
    text = "**⎉╎تم إنشـاء جروبات التخزين .. بنجـاح ✓**\n"
    for var, (chat_id, link) in created.items():
        text += f"\n**• {names[var]}:** `{chat_id}`"
        if link:
            text += f"\n  {link}"
    persisted = await persist_log_group_vars(created)
    if persisted:
        text += "\n\n**⎉╎تم حفظهم في Railway والبوت هيعيد التشغيل لوحده ✓**"
    else:
        text += (
            "\n\n**- ضيف الـ IDs دي كـ Variables في Railway:**\n"
            + "\n".join(
                f"`{var} = {chat_id}`" for var, (chat_id, _l) in created.items()
            )
            + "\n**- وبعدين ابعت `.تحديث`**"
        )
    await edit_or_reply(event, text)
