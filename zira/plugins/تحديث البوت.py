# Mido - Heroku deploy updater (.تحديث البوت)
# Source (read-only): ZThon zira/plugins/تحديث البوت.py
# (ZED's التحديث.py has the same deploy flow as a `.تحديث البوت` sub-command of
# its `.تحديث` updater; Mido already has `.تحديث` as a Railway redeploy in
# التحشيث.py, so only the Heroku deploy command is ported here, under its own
# distinct pattern `.تحديث البوت`.)
# Mido adaptations:
#   - heroku3 is imported lazily: a missing library, missing HEROKU_API_KEY /
#     HEROKU_APP_NAME, or an unreachable Heroku API can never break plugin
#     loading; the command replies with a clear Arabic message instead.
#   - Config has no HEROKU_* attributes in Mido, so credentials are read with
#     getattr(Config, ...) falling back to os.environ.
#   - Upstream repo/branch default to Mido's repo (ipmoonml-cmd/mido, main).
#     The sample config still defaults UPSTREAM_REPO to the old ZThon URL, so
#     that stale value is ignored; a custom UPSTREAM_REPO env/config value is
#     honoured when it points somewhere else.
#   - os.chdir("/app") only happens when /app exists (Heroku dyno); locally
#     the bot stays in its own repo directory.
#   - Restart after a successful deploy uses the heroku app object found here
#     (upstream used a HEROKU_APP object from its own __init__, which Mido
#     does not define).

import asyncio
import contextlib
import os
import sys
from asyncio.exceptions import CancelledError
from os import environ, execle
from time import sleep

import urllib3
from git import Repo
from git.exc import GitCommandError, InvalidGitRepositoryError, NoSuchPathError

from . import zedub
from ..Config import Config
from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply
from ..sql_helper.global_collection import (
    add_to_collectionlist,
    del_keyword_collectionlist,
    get_collectionlist_items,
)

plugin_category = "الادوات"
cmdhd = Config.COMMAND_HAND_LER
ENV = bool(os.environ.get("ENV", False))
LOGS = logging.getLogger(__name__)
# -- Constants -- #

_HEROKU_API_KEY = getattr(Config, "HEROKU_API_KEY", None) or os.environ.get(
    "HEROKU_API_KEY"
)
_HEROKU_APP_NAME = getattr(Config, "HEROKU_APP_NAME", None) or os.environ.get(
    "HEROKU_APP_NAME"
)

_UPSTREAM_REPO = getattr(Config, "UPSTREAM_REPO", None) or os.environ.get(
    "UPSTREAM_REPO", ""
)
if (
    not _UPSTREAM_REPO
    or _UPSTREAM_REPO == "zel"
    or "ZThon" in _UPSTREAM_REPO
    or "Zilzalll" in _UPSTREAM_REPO
):
    # Stale ZThon default left in the sample config; Mido lives here.
    OFF_REPO = "https://github.com/ipmoonml-cmd/mido"
else:
    OFF_REPO = _UPSTREAM_REPO
UPSTREAM_REPO_BRANCH = os.environ.get("UPSTREAM_REPO_BRANCH", "main")

REPO_REMOTE_NAME = "temponame"
IFFUCI_ACTIVE_BRANCH_NAME = UPSTREAM_REPO_BRANCH
NO_HEROKU_APP_CFGD = "no heroku application found, but a key given? 😕 "
HEROKU_GIT_REF_SPEC = f"HEAD:refs/heads/{UPSTREAM_REPO_BRANCH}"
RESTARTING_APP = "re-starting heroku application"
IS_SELECTED_DIFFERENT_BRANCH = (
    "looks like a custom branch {branch_name} "
    "is being used:\n"
    "in this case, Updater is unable to identify the branch to be updated."
    "please check out to an official branch, and re-start the updater."
)


# -- Constants End -- #

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

requirements_path = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "requirements.txt"
)


async def gen_chlog(repo, diff):
    d_form = "%d/%m/%y"
    return "".join(
        f"  • {c.summary} ({c.committed_datetime.strftime(d_form)}) <{c.author}>\n"
        for c in repo.iter_commits(diff)
    )


async def update_requirements():
    reqs = str(requirements_path)
    try:
        process = await asyncio.create_subprocess_shell(
            " ".join([sys.executable, "-m", "pip", "install", "-r", reqs]),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await process.communicate()
        return process.returncode
    except Exception as e:
        return repr(e)


async def update_bot(event, repo, ups_rem, ac_br):
    """Local (non-Heroku) update path, kept for parity with upstream.

    Not used by the `.تحديث البوت` handler below (that always deploys to
    Heroku); Mido's own `.تحديث` command handles Railway updates.
    """
    try:
        ups_rem.pull(ac_br)
    except GitCommandError:
        repo.git.reset("--hard", "FETCH_HEAD")
    await update_requirements()
    sandy = await event.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**•⎆┊تم التحـديث ⎌ بنجـاح**\n**•⎆┊جـارِ إعـادة تشغيـل البوت ⎋ **\n"
        "**•⎆┊انتظـر مـن 2 - 1 دقيقـه . . .📟**"
    )
    await event.client.disconnect()
    args = [sys.executable, "-m", "zira"]
    execle(sys.executable, *args, environ)
    return sandy


async def deploy(event, repo, ups_rem, ac_br, txt):
    if _HEROKU_API_KEY is None:
        return await event.edit(
            "ᯓ Mido - تحـديثـات السـورس\n **•─────────────────•**\n"
            "** ⪼ لم تقـم بوضـع مربـع فـار HEROKU_API_KEY اثنـاء التنصيب وهـذا خطـأ .. "
            "قم بضبـط المتغيـر أولاً لتحديث البوت ..؟!**",
            link_preview=False,
        )
    try:
        import heroku3
    except ImportError:
        return await event.edit(
            "ᯓ Mido - تحـديثـات السـورس\n **•─────────────────•**\n"
            "** ⪼ مكتبة `heroku3` غير مثبتة .. لا يمكن التنصيب على هيروكو ؟!**",
            link_preview=False,
        )
    try:
        heroku = heroku3.from_key(_HEROKU_API_KEY)
        heroku_applications = heroku.apps()
    except Exception as e:  # noqa: BLE001 - Heroku unreachable, don't crash
        LOGS.warning("Heroku apps() failed: %s", e)
        return await event.edit(
            f"{txt}\n**- تعذر الاتصال بهيروكو ؟!**\n`{e}`"
        )
    if _HEROKU_APP_NAME is None:
        await event.edit(
            "ᯓ Mido - تحـديثـات السـورس\n **•─────────────────•**\n"
            "** ⪼ لم تقـم بوضـع مربـع فـار HEROKU_APP_NAME اثنـاء التنصيب وهـذا خطـأ .. "
            "قم بضبـط المتغيـر أولاً لتحديث البوت ..؟!**",
            link_preview=False,
        )
        return
    heroku_app = next(
        (app for app in heroku_applications if app.name == _HEROKU_APP_NAME),
        None,
    )

    if heroku_app is None:
        await event.edit(
            f"{txt}\n" "**- بيانات اعتماد هيروكو غير صالحة لتنصيب تحديث البوت**"
        )
        return
    sandy = await event.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**✾╎جـارِ . . تنصـيب التحـديث الجـذري ⎌**\n"
        "**✾╎يـرجى الانتظـار حتى تنتـهي العمليـة ⎋**\n"
        "**✾╎عادة ما يستغرق هـذا التحديث من 5 - 4 دقائـق 📟**"
    )
    try:
        ulist = get_collectionlist_items()
        for i in ulist:
            if i == "restart_update":
                del_keyword_collectionlist("restart_update")
    except Exception as e:
        LOGS.error(e)
    try:
        add_to_collectionlist("restart_update", [sandy.chat_id, sandy.id])
    except Exception as e:
        LOGS.error(e)
    ups_rem.fetch(ac_br)
    repo.git.reset("--hard", "FETCH_HEAD")
    heroku_git_url = heroku_app.git_url.replace(
        "https://", f"https://api:{_HEROKU_API_KEY}@"
    )

    if "heroku" in repo.remotes:
        remote = repo.remote("heroku")
        remote.set_url(heroku_git_url)
    else:
        remote = repo.create_remote("heroku", heroku_git_url)
    try:
        remote.push(refspec=HEROKU_GIT_REF_SPEC, force=True)
    except Exception as error:
        await event.edit(f"{txt}\n**Error log:**\n`{error}`")
        return
    try:
        build_status = heroku_app.builds(order_by="created_at", sort="desc")[0]
    except Exception as e:  # noqa: BLE001
        LOGS.warning("Heroku builds() failed: %s", e)
        return await event.edit(f"{txt}\n**- تعذر التحقق من حالة البناء ؟!**\n`{e}`")
    if build_status.status == "failed":
        return await edit_delete(
            event, "`Build failed!\n" "Cancelled or there were some errors...`"
        )
    try:
        remote.push(f"{UPSTREAM_REPO_BRANCH}:main", force=True)
    except Exception as error:
        await event.edit(f"{txt}\n**Here is the error log:**\n`{error}`")
        return
    await event.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**•⎆┊انت منصب التحديث سابقـاً 🤷🏻‍♀\n"
        "•⎆┊لـذلك سـوف يتـم إعـادة التشغيـل فقـط 🌐 **"
    )
    with contextlib.suppress(CancelledError):
        await event.client.disconnect()
        try:
            heroku_app.restart()
        except Exception as e:  # noqa: BLE001
            LOGS.warning("Heroku restart() failed: %s", e)


@zedub.zed_cmd(
    pattern="تحديث البوت$",
    command=("تحديث البوت", plugin_category),
    info={
        "header": "لـ تنصيب تحديث البوت على هيروكو من آخر نسخة على جيتهاب",
        "الاستخدام": "{tr}تحديث البوت",
    },
)
async def upstream(event):
    """Deploy the latest upstream code to Heroku."""
    if ENV:
        if _HEROKU_API_KEY is None or _HEROKU_APP_NAME is None:
            return await edit_or_reply(
                event,
                "**- بيانات اعتماد تنصيبك غير صالحة لتنصيب تحديث البوت ❕❌**\n"
                "**- يجب تعييـن قيـم مربعـات الفارات التالية يدوياً من حساب هيروكـو 🛂**\n\n\n"
                "**- مربـع مفتـاح هيروكـو :** HEROKU_API_KEY\n"
                "**- مربـع اسـم التطبيـق :** HEROKU_APP_NAME",
            )
    elif os.path.exists("config.py"):
        return await edit_delete(
            event,
            "انت على استضافة ذاتية .. حدّث بـ `git pull` ثم أعد التشغيل، "
            f"أو استخدم `{cmdhd}تحديث` للتحديث عبر Railway",
        )
    event = await edit_or_reply(
        event,
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⪼ يتم تنصيب التحديث  انتظر 🌐 ،**",
    )
    off_repo = OFF_REPO
    if os.path.isdir("/app"):
        os.chdir("/app")
    try:
        txt = (
            "`Oops.. Updater cannot continue due to "
            + "some problems occured`\n\n**LOGTRACE:**\n"
        )
        repo = Repo()
    except NoSuchPathError as error:
        await event.edit(f"{txt}\n`directory {error} is not found`")
        return
    except GitCommandError as error:
        await event.edit(f"{txt}\n`Early failure! {error}`")
        return
    except InvalidGitRepositoryError:
        repo = Repo.init()
        origin = repo.create_remote("upstream", off_repo)
        origin.fetch()
        repo.create_head(UPSTREAM_REPO_BRANCH, origin.refs[UPSTREAM_REPO_BRANCH])
        repo.heads[UPSTREAM_REPO_BRANCH].set_tracking_branch(
            origin.refs[UPSTREAM_REPO_BRANCH]
        )
        repo.heads[UPSTREAM_REPO_BRANCH].checkout(True)
    with contextlib.suppress(BaseException):
        repo.create_remote("upstream", off_repo)
    zzz1 = await event.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**"
    )
    await asyncio.sleep(1)
    zzz2 = await zzz1.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟷𝟶 ▬▭▭▭▭▭▭▭▭"
    )
    await asyncio.sleep(1)
    zzz3 = await zzz2.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟸𝟶 ▬▬▭▭▭▭▭▭▭▭"
    )
    await asyncio.sleep(1)
    zzz4 = await zzz3.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟹𝟶 ▬▬▬▭▭▭▭▭▭▭"
    )
    await asyncio.sleep(1)
    zzz5 = await zzz4.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟺𝟶 ▬▬▬▬▭▭▭▭▭▭"
    )
    await asyncio.sleep(1)
    zzz6 = await zzz5.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟻𝟶 ▬▬▬▬▬▭▭▭▭▭"
    )
    await asyncio.sleep(1)
    zzz7 = await zzz6.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟼𝟶 ▬▬▬▬▬▬▭▭▭▭"
    )
    await asyncio.sleep(1)
    zzz8 = await zzz7.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟽𝟶 ▬▬▬▬▬▬▬▭▭▭"
    )
    await asyncio.sleep(1)
    zzz9 = await zzz8.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟾𝟶 ▬▬▬▬▬▬▬▬▭▭"
    )
    await asyncio.sleep(1)
    zzzz10 = await zzz9.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟿𝟶 ▬▬▬▬▬▬▬▬▬▭"
    )
    await asyncio.sleep(1)
    zzzz11 = await zzzz10.edit(
        "ᯓ Mido - تحـديثـات السـورس\n**•─────────────────•**\n\n"
        "**⇜ يتـم تحـديث البوت .. انتظـر . . .🌐**\n\n%𝟷𝟶𝟶 ▬▬▬▬▬▬▬▬▬▬💯"
    )
    try:
        ac_br = repo.active_branch.name
    except Exception:
        ac_br = UPSTREAM_REPO_BRANCH
    ups_rem = repo.remote("upstream")
    ups_rem.fetch(ac_br)
    await deploy(zzzz11, repo, ups_rem, ac_br, txt)
