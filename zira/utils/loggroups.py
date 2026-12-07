"""Automatic creation of the bot's two log/storage groups.

- "تخزين السورس"  -> PRIVATE_GROUP_BOT_API_ID (main log group, BOTLOG_CHATID)
- "تخزين الخاص"   -> PM_LOGGER_GROUP_ID (private-message log group)

`ensure_log_groups(client)` creates-or-reuses whichever group is missing
and saves its id as a gvar; it returns {var_name: (chat_id, invite_link)}.

Create-once rule: a group is created ONLY the first time. On later
starts the existing group is found by its exact title in the account's
dialogs (`find_existing_log_group`) and reused — Telegram itself is the
source of truth, so no duplicates are created even if the database is
wiped or the Railway token was never set.

Persistence across Railway redeploys: when the Railway token is
configured, `persist_log_group_vars()` also saves the ids as Railway
variables (see zira/utils/railway.py). Without the token the ids live
only as gvars, and the dialog-name search is what prevents duplicates.
"""

import logging

from telethon.utils import get_peer_id

from ..Config import Config
from ..sql_helper.globals import addgvar, gvarstatus
from .railway import (
    railway_configured,
    railway_project_id_for_service,
    railway_redeploy,
    railway_set_variable,
)
from .tools import create_supergroup

LOGS = logging.getLogger(__name__)

LOG_GROUP_SPECS = (
    (
        "PRIVATE_GROUP_BOT_API_ID",
        "تخزين السورس",
        "مجموعة تخزين السورس الخاصة ببوت Mido",
    ),
    (
        "PM_LOGGER_GROUP_ID",
        "تخزين الخاص",
        "مجموعة التخزين الخاص (رسائل الخاص) الخاصة ببوت Mido",
    ),
)


def log_group_configured(var):
    """True when the group id is set via env var or gvar."""
    env_value = getattr(Config, var, 0) or 0
    if var == "PM_LOGGER_GROUP_ID":
        return env_value not in (0, -100) or gvarstatus(var) is not None
    return env_value != 0 or gvarstatus(var) is not None


async def find_existing_log_group(client, name):
    """Find an existing megagroup with this exact title. Returns its id or None.

    Telegram itself is the source of truth: if a group with this name
    already exists, reuse it instead of creating a duplicate. The id is
    returned in the same -100... form that create_supergroup returns.
    Any error (e.g. dialogs not reachable) is logged and yields None.
    """
    try:
        async for dialog in client.iter_dialogs():
            entity = dialog.entity
            if dialog.title == name and getattr(entity, "megagroup", False):
                return get_peer_id(entity)
    except Exception as e:
        LOGS.error(f"Failed to search dialogs for log group {name}: {e}")
    return None


async def ensure_log_groups(client):
    """Create-or-reuse the missing log groups. Returns {var: (chat_id, link)}."""
    created = {}
    for var, name, descript in LOG_GROUP_SPECS:
        if log_group_configured(var):
            continue
        existing_id = await find_existing_log_group(client, name)
        if existing_id is not None:
            addgvar(var, existing_id)
            created[var] = (existing_id, None)
            LOGS.info(f"Reusing existing log group {name}: {existing_id}")
            continue
        result = await create_supergroup(
            name, client, Config.TG_BOT_USERNAME, descript, None
        )
        if result[0] == "error":
            LOGS.error(f"Failed to create log group {name}: {result[1]}")
            continue
        invite, chat_id = result
        addgvar(var, chat_id)
        created[var] = (chat_id, getattr(invite, "link", None))
        LOGS.info(f"Created log group {name}: {chat_id}")
    return created


async def persist_log_group_vars(created):
    """Save created group ids as Railway variables + redeploy.

    Returns True when everything was persisted and a redeploy was
    triggered; False otherwise (the caller then shows manual steps).
    """
    if not created or not railway_configured():
        return False
    try:
        project_id = await railway_project_id_for_service(
            Config.RAILWAY_TOKEN, Config.RAILWAY_SERVICE_ID
        )
        if not project_id:
            return False
        for var, (chat_id, _link) in created.items():
            ok = await railway_set_variable(
                Config.RAILWAY_TOKEN,
                project_id,
                Config.RAILWAY_SERVICE_ID,
                Config.RAILWAY_ENVIRONMENT_ID,
                var,
                str(chat_id),
            )
            if not ok:
                return False
        return await railway_redeploy()
    except Exception as e:
        LOGS.error(f"Failed to persist log group vars on Railway: {e}")
        return False


def apply_log_group_config():
    """Refresh Config + the zira package globals from the log-group gvars.

    `zira/__init__.py` resolves BOTLOG_CHATID / PM_LOGGER_GROUP_ID once at
    import time, so when the groups are first created in this same run the
    live config is stale (BOTLOG off, BOTLOG_CHATID "me", PM group -100)
    until the next restart. Re-read the gvars saved by
    `ensure_log_groups()` and apply them now — mirroring the
    `__init__.py` resolution (BOTLOG_CHATID is the source group id, with
    the "-100" prefix handling) — so plugins loaded after startup see the
    real group ids and the bot is added to the groups in this same run.
    Only a var whose gvar exists is touched.
    """
    import zira

    source_gvar = gvarstatus("PRIVATE_GROUP_BOT_API_ID")
    if source_gvar is not None:
        try:
            source_id = int(source_gvar)
        except (TypeError, ValueError):
            LOGS.error(f"Bad PRIVATE_GROUP_BOT_API_ID gvar: {source_gvar!r}")
        else:
            Config.PRIVATE_GROUP_BOT_API_ID = source_id
            if str(source_id)[0] != "-":
                Config.BOTLOG_CHATID = int(f"-{source_id}")
            else:
                Config.BOTLOG_CHATID = source_id
            Config.BOTLOG = True
            zira.BOTLOG_CHATID = Config.BOTLOG_CHATID
            zira.BOTLOG = True
            LOGS.info(f"Applied log group config: BOTLOG_CHATID={Config.BOTLOG_CHATID}")
    pm_gvar = gvarstatus("PM_LOGGER_GROUP_ID")
    if pm_gvar is not None:
        try:
            pm_id = int(pm_gvar)
        except (TypeError, ValueError):
            LOGS.error(f"Bad PM_LOGGER_GROUP_ID gvar: {pm_gvar!r}")
        else:
            if str(pm_id)[0] != "-":
                Config.PM_LOGGER_GROUP_ID = int(f"-{pm_id}")
            else:
                Config.PM_LOGGER_GROUP_ID = pm_id
            zira.PM_LOGGER_GROUP_ID = Config.PM_LOGGER_GROUP_ID
            LOGS.info(
                f"Applied log group config: PM_LOGGER_GROUP_ID={Config.PM_LOGGER_GROUP_ID}"
            )


async def ensure_log_groups_startup(client):
    """Startup hook: create-or-reuse the missing log groups.

    Always runs (no Railway token required): without the token the ids
    live as gvars, and the dialog-name search in ensure_log_groups is
    what prevents duplicates across redeploys even if the DB is wiped.
    When the Railway token IS configured, the ids are additionally
    persisted as Railway variables (which triggers a redeploy).
    """
    if all(log_group_configured(var) for var, _n, _d in LOG_GROUP_SPECS):
        return {}
    if not getattr(Config, "AUTO_CREATE_LOG_GROUPS", True):
        # Creation is off: still refresh Config from any previously saved
        # group ids so existing groups keep working, but create nothing.
        LOGS.info(
            "إنشاء مجموعات السجل التلقائي معطّل (AUTO_CREATE_LOG_GROUPS=false)"
        )
        apply_log_group_config()
        return {}
    created = await ensure_log_groups(client)
    apply_log_group_config()
    if created and railway_configured():
        await persist_log_group_vars(created)
    return created
