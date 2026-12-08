# Mido - الكيثاب (upload a replied file to GitHub: .كومنت)
# Source (read-only): ZED userbot/plugins/الكيثاب.py
# Mido adaptations:
#   - ONLY the `.كومنت` command is ported. ZED's `.كيثاب <username>` (GitHub
#     user profile info) is INTENTIONALLY NOT ported: Mido already has
#     `.كيثاب <user/repo>` (zira/plugins/التحميل.py) which downloads a repo
#     as a ZIP, and the two patterns overlap - registering both would make
#     both handlers fire on every `.كيثاب ...`. Mido's version is kept.
#   - `github` (PyGithub) is imported lazily inside the handler: a missing
#     library can never break plugin loading. (PyGithub 2.11.0 IS installed
#     in the local venv, but the lazy import keeps deploys without it safe.)
#   - Token/repo are read from Config/env at command time, never hardcoded:
#     GITHUB_ACCESS_TOKEN / GIT_REPO_NAME.
#   - Upload path changed from upstream's `userbot/plugins/` to Mido's
#     `zira/plugins/`, and the target branch is the repo's default branch
#     instead of hardcoded `master`.
#   - The downloaded file is removed after the commit (upstream left it).

import os
from datetime import datetime

from . import zedub
from ..Config import Config
from ..core.logger import logging
from ..core.managers import edit_delete, edit_or_reply

plugin_category = "الادوات"
LOGS = logging.getLogger(__name__)


def _github_credentials():
    token = getattr(Config, "GITHUB_ACCESS_TOKEN", None) or os.environ.get(
        "GITHUB_ACCESS_TOKEN"
    )
    repo_name = getattr(Config, "GIT_REPO_NAME", None) or os.environ.get(
        "GIT_REPO_NAME"
    )
    return token, repo_name


@zedub.zed_cmd(
    pattern="كومنت$",
    command=("كومنت", plugin_category),
    info={
        "header": "لـ رفع ملف (بالرد عليه) الى مستودعك على كيثاب Github",
        "الاسـتخـدام": "{tr}كومنت بالرد على ملف",
        "مثــال": "{tr}كومنت بالرد على ملف بايثون لرفعه لمجلد zira/plugins",
    },
)
async def upload_to_github(event):
    if event.fwd_from:
        return
    token, repo_name = _github_credentials()
    if token is None:
        await edit_delete(
            event, "`Please ADD Proper Access Token from github.com`", 5
        )
        return
    if repo_name is None:
        await edit_delete(
            event, "`Please ADD Proper Github Repo Name of your userbot`", 5
        )
        return
    reply_message = await event.get_reply_message()
    if reply_message is None or reply_message.media is None:
        return await edit_delete(
            event, "**- قم بالرد على ملف لرفعه على كيثاب ؟!**", 5
        )
    status = await edit_or_reply(event, "Processing ...")
    start = datetime.now()
    try:
        downloaded_file_name = await event.client.download_media(
            reply_message.media
        )
    except Exception as e:
        return await status.edit(str(e))
    if not downloaded_file_name:
        return await status.edit("**- تعذر تحميل الملف ؟!**")
    try:
        end = datetime.now()
        ms = (end - start).seconds
        await status.edit(
            "Downloaded to `{}` in {} seconds.".format(downloaded_file_name, ms)
        )
        await status.edit("Committing to Github....")
        await _git_commit(downloaded_file_name, status, token, repo_name)
    finally:
        try:
            os.remove(downloaded_file_name)
        except OSError:
            pass


async def _git_commit(file_name, status, access_token, repo_name):
    try:
        from github import Github
    except ImportError:
        return await status.edit(
            "**- مكتبة `PyGithub` غير مثبتة ؟!**\n"
            "**- ثبّتها بـ:** `pip install PyGithub`"
        )
    base_name = os.path.basename(file_name)
    try:
        with open(file_name, "r", encoding="utf-8", errors="replace") as file:
            commit_data = file.read()
    except Exception as e:  # noqa: BLE001
        return await status.edit(f"**- تعذر قراءة الملف ؟!**\n`{e}`")
    try:
        g = Github(access_token)
        repo = g.get_repo(repo_name)
        branch = repo.default_branch or "main"
        target_path = f"zira/plugins/{base_name}"
        try:
            repo.get_contents(target_path, ref=branch)
            return await status.edit("`File Already Exists`")
        except Exception:  # noqa: BLE001 - 404 means it does not exist yet
            pass
        repo.create_file(
            target_path, "Uploaded New Plugin", commit_data, branch=branch
        )
    except Exception as e:  # noqa: BLE001
        LOGS.warning("GitHub commit failed: %s", e)
        return await status.edit(f"Cannot Upload Plugin\n`{e}`")
    clean_repo = repo_name.strip()
    await status.edit(
        f"`Commited On Your Github Repo`\n\n"
        f"[Your PLUGINS](https://github.com/{clean_repo}/tree/{branch}/zira/plugins/)"
    )
