from ..Config import Config
from ..core.managers import edit_delete, edit_or_reply
from ..utils.railway import railway_configured, railway_redeploy
from . import zedub

plugin_category = "الادوات"


@zedub.zed_cmd(
    pattern="تحديث$",
    command=("تحديث", plugin_category),
    info={
        "header": "لـ تحديث البوت على Railway من آخر نسخة على جيتهاب",
        "الاستخدام": "{tr}تحديث",
    },
    disable_errors=True,
)
async def _(event):
    "لـ تحديث البوت (Redeploy على Railway)"
    if not railway_configured():
        return await edit_delete(
            event,
            "**- التحديث التلقائي مش متظبط لسه ؟!**\n"
            "**- ضيف المتغيرات دي في Railway (Variables):**\n\n"
            "`RAILWAY_TOKEN`\n`RAILWAY_SERVICE_ID`\n`RAILWAY_ENVIRONMENT_ID`\n\n"
            "**- التوكن من:** railway.com/account/tokens\n"
            "**- والـ IDs من رابط السيرفس في الداشبورد**",
        )
    msg = await edit_or_reply(
        event,
        "**⎉╎جـارِ تحديث البوت من جيتهاب ...**\n**⎉╎البوت هيتقفل ويرجع بعد شوية (البناء بياخد كام دقيقة)**",
    )
    try:
        ok = await railway_redeploy()
    except Exception as e:
        return await msg.edit(f"**- خطـأ أثناء التحديث:**\n`{e}`")
    if ok:
        await msg.edit(
            "**⎉╎تم إرسال أمر التحديث .. بنجاح ✓**\n**⎉╎البوت هيعيد التشغيل لوحده بالنسخة الجديدة**",
        )
    else:
        await msg.edit("**- التحديث ما تمش .. جرّب تاني بعد شوية**")
