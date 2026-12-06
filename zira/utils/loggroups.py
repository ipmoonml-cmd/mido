"""Automatic creation of the bot's two log/storage groups.

- "تخزين السورس"  -> PRIVATE_GROUP_BOT_API_ID (main log group, BOTLOG_CHATID)
- "تخزين الخاص"   -> PM_LOGGER_GROUP_ID (private-message log group)

`ensure_log_groups(client)` creates whichever group is missing, saves its
id as a gvar, and returns {var_name: (chat_id, invite_link)}.
Persistence across Railway redeploys needs the ids as Railway variables;
`persist_log_group_vars()` does that through the Railway API when the
Railway token is configured (see zira/utils/railway.py).
"""

import logging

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


async def ensure_log_groups(client):
    """Create the missing log groups. Returns {var: (chat_id, link)}."""
    created = {}
    for var, name, descript in LOG_GROUP_SPECS:
        if log_group_configured(var):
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


async def ensure_log_groups_startup(client):
    """Startup hook: create missing log groups when Railway is configured.

    Only runs when the Railway token is set, so the ids can be persisted
    as Railway variables (otherwise a redeploy would create duplicates).
    """
    if not railway_configured():
        return {}
    if all(log_group_configured(var) for var, _n, _d in LOG_GROUP_SPECS):
        return {}
    created = await ensure_log_groups(client)
    if created:
        await persist_log_group_vars(created)
    return created
