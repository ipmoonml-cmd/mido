"""Railway GraphQL API helpers (redeploy + variables).

Used by the `.تحديث` command and by the log-group auto-creation, so the
bot can update itself on Railway without opening the dashboard.

Needs three Railway variables (env-only, never baked into the repo):
    RAILWAY_TOKEN          account API token (railway.com/account/tokens)
    RAILWAY_SERVICE_ID     service id, from the dashboard URL
    RAILWAY_ENVIRONMENT_ID environment id, from the dashboard URL
"""

import logging

from ..Config import Config
from ..helpers.utils.http import apost

LOGS = logging.getLogger(__name__)

RAILWAY_GRAPHQL = "https://backboard.railway.app/graphql/v2"
# Cloudflare's WAF blocks default Python user agents on backboard.
_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "railway-cli/4.44.0",
}


def railway_configured():
    return bool(
        Config.RAILWAY_TOKEN
        and Config.RAILWAY_SERVICE_ID
        and Config.RAILWAY_ENVIRONMENT_ID
    )


async def railway_graphql(token, query):
    """POST a GraphQL query/mutation; returns the parsed `data` dict.

    Raises on HTTP errors, GraphQL `errors`, or an empty body.
    """
    resp = await apost(
        RAILWAY_GRAPHQL,
        json={"query": query},
        headers={"Authorization": f"Bearer {token}", **_HEADERS},
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Railway API HTTP {resp.status_code}: {resp.text[:200]}")
    payload = resp.json()
    if payload.get("errors"):
        raise RuntimeError(f"Railway API: {payload['errors'][0].get('message')}")
    return payload.get("data") or {}


async def railway_redeploy(token=None, service_id=None, environment_id=None):
    """Trigger a Railway redeploy (rebuilds from the latest GitHub commit)."""
    token = token or Config.RAILWAY_TOKEN
    service_id = service_id or Config.RAILWAY_SERVICE_ID
    environment_id = environment_id or Config.RAILWAY_ENVIRONMENT_ID
    data = await railway_graphql(
        token,
        f'mutation {{ serviceInstanceRedeploy(serviceId: "{service_id}", environmentId: "{environment_id}") }}',
    )
    return bool(data.get("serviceInstanceRedeploy"))


async def railway_project_id_for_service(token, service_id):
    """Find the project id that owns a service (needed for variableUpsert)."""
    data = await railway_graphql(
        token,
        "{ me { projects { edges { node { id services { edges { node { id } } } } } } } }",
    )
    for edge in (data.get("me") or {}).get("projects", {}).get("edges", []):
        node = edge.get("node") or {}
        for svc in (node.get("services") or {}).get("edges", []):
            if (svc.get("node") or {}).get("id") == service_id:
                return node.get("id")
    return None


async def railway_set_variable(token, project_id, service_id, environment_id, name, value):
    """Upsert one service variable on Railway. Returns True on success."""
    query = (
        "mutation { variableUpsert(input: { "
        f'projectId: "{project_id}", environmentId: "{environment_id}", '
        f'serviceId: "{service_id}", name: "{name}", value: "{value}"'
        " }) }"
    )
    data = await railway_graphql(token, query)
    return bool(data.get("variableUpsert"))
