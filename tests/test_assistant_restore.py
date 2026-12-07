# -*- coding: utf-8 -*-
"""Regression tests for the assistant-bot restore round.

Static (AST/text) checks only: nothing here imports zira and nothing
connects to Telegram. Covers:
- log-group creation path (search-before-create, gvar save, config refresh,
  fresh BOTLOG reads in startup.py),
- panel send path (assistant bot first, to the command's chat; short notice),
- chat-service session open/close wiring,
- assistant /start + owner commands registered,
- inline file-manager fixes (CC.clear(), PATH guard, thumb exists check),
- bot_pms owner None-text guard, botcontrols None guards,
- no duplicate top-level handler names in the assistant modules,
- zedhack.py untouched (size only — its content is never read here).
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSISTANT = ROOT / "zira" / "assistant"
PLUGINS = ROOT / "zira" / "plugins"
UTILS = ROOT / "zira" / "utils"


def _read(path):
    return Path(path).read_text(encoding="utf-8")


def _parse(path):
    return ast.parse(_read(path))


def _top_level_func_names(path):
    tree = _parse(path)
    return [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def _decorator_sources(path):
    """Source text of every decorator on every function in the file."""
    tree = _parse(path)
    src = _read(path)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                out.append(ast.get_source_segment(src, dec) or "")
    return out


def _panel_files():
    """The two plugin files that define _send_panel (names are #U-escaped)."""
    found = []
    for path in PLUGINS.glob("*.py"):
        if "_send_panel" in _read(path):
            found.append(path)
    return found


# ── log groups ──────────────────────────────────────────────────────────────

def test_log_group_specs_cover_both_groups():
    src = _read(UTILS / "loggroups.py")
    assert "تخزين السورس" in src
    assert "تخزين الخاص" in src
    assert "PRIVATE_GROUP_BOT_API_ID" in src
    assert "PM_LOGGER_GROUP_ID" in src


def test_log_group_search_before_create():
    """Existing groups are found by name first; creation is the fallback."""
    src = _read(UTILS / "loggroups.py")
    search_pos = src.index("find_existing_log_group")
    create_pos = src.index("create_supergroup", search_pos)
    assert search_pos < create_pos
    assert "iter_dialogs" in src
    assert "megagroup" in src
    # ids are saved as gvars when a group is reused or created
    assert src.count("addgvar(var, ") >= 2


def test_log_group_startup_hook_runs_first_and_refreshes_config():
    main = _read(ROOT / "zira" / "__main__.py")
    assert "ensure_log_groups_startup(zedub)" in main
    # hook runs before plugin loading
    assert main.index("ensure_log_groups_startup") < main.index('load_plugins("plugins")')
    src = _read(UTILS / "loggroups.py")
    assert "apply_log_group_config()" in src
    # the hook refreshes config right after creating/reusing groups
    hook = src[src.index("async def ensure_log_groups_startup"):]
    assert "apply_log_group_config()" in hook


def test_startup_reads_fresh_botlog():
    """startup.py must not trust its import-time BOTLOG binding: on the
    first run the groups are created in this same process, so the
    module-level value is stale (False) and verify/startupmessage would
    silently skip."""
    src = _read(UTILS / "startup.py")
    assert "zira.BOTLOG" in src
    assert "zira.BOTLOG_CHATID" in src
    verify = src[src.index("async def verifyLoggerGroup"):]
    assert "zira.BOTLOG" in verify


# ── panels ──────────────────────────────────────────────────────────────────

def test_panel_files_send_from_assistant_bot_to_command_chat():
    files = _panel_files()
    assert len(files) == 2, f"expected 2 _send_panel files, got {files}"
    for path in files:
        src = _read(path)
        # assistant bot first, to the chat where the command was typed
        assert "zedub.tgbot.send_message(" in src
        assert "event.chat_id, text, buttons=buttons" in src
        # never falls back to dead user-account buttons when buttons exist
        assert "الأزرار مبتشتغلش" not in src
        assert "اللوحة بأزرار" in src


def test_panel_fallback_notice_is_short():
    """The old long notice confused users; the fallback must stay short."""
    for path in _panel_files():
        src = _read(path)
        assert "مبتشتغلش من حساب مستخدم" not in src


# ── chat service ────────────────────────────────────────────────────────────

def test_chat_service_wiring():
    src = _read(ASSISTANT / "chat_service.py")
    for name in ("open_session", "close_session", "is_session_open",
                 "get_session", "get_open_sessions"):
        assert name in src
    # connect button + end button + /end + named connect + owner list
    assert 'data=b"chat_connect"' in src
    assert 'data=b"chat_end"' in src
    assert r"^/end$" in src
    assert "توصل مع" in src
    assert "/المحادثات" in src


def test_chat_session_sql_has_open_close():
    src = _read(ROOT / "zira" / "sql_helper" / "chat_sessions_sql.py")
    for fn in ("def open_session(", "def close_session(", "def is_session_open(",
               "def get_session(", "def get_open_sessions("):
        assert fn in src


# ── assistant commands registered ───────────────────────────────────────────

def test_start_handler_registered():
    decs = _decorator_sources(ASSISTANT / "bot_pms.py")
    assert any("/start" in d for d in decs), "no /start handler in bot_pms.py"
    # /info is a separate handler (must not shadow the /start function name)
    assert any("/info" in d for d in decs)


def test_owner_bot_commands_registered():
    decs = _decorator_sources(ASSISTANT / "botcontrols.py")
    joined = "\n".join(decs)
    for pat in ("/help", "/broadcast", "/ban", "/unban"):
        assert pat in joined, f"{pat} handler missing in botcontrols.py"


def test_no_duplicate_handler_names_in_assistant():
    """Duplicate top-level function names used to shadow handlers
    (two bot_start, two ban_botpms, two ban_starters)."""
    for name in ("bot_pms.py", "botcontrols.py"):
        names = _top_level_func_names(ASSISTANT / name)
        dupes = {n for n in names if names.count(n) > 1}
        assert not dupes, f"{name} has duplicate function names: {dupes}"


# ── fixed crashes ───────────────────────────────────────────────────────────

def test_bot_pms_owner_media_guard():
    """Owner sending media without a caption used to crash on
    event.text.startswith (None has no startswith)."""
    src = _read(ASSISTANT / "bot_pms.py")
    assert "event.text and event.text.startswith" in src


def test_botcontrols_none_guards():
    src = _read(ASSISTANT / "botcontrols.py")
    assert "get_all_starters() or []" in src
    assert "get_all_bl_users() or []" in src


def test_broadcast_counts_blocked_users():
    src = _read(ASSISTANT / "botcontrols.py")
    assert "blocked_users.append(" in src


def test_inlinefm_paste_clears_clipboard():
    src = _read(ASSISTANT / "inlinefm.py")
    assert "CC.clear()" in src
    # the old no-op attribute reference (missing parens) must be gone
    assert not re.search(r"CC\.clear\s*$", src, re.MULTILINE)


def test_inlinefm_thumb_guard_and_path_guard():
    src = _read(ASSISTANT / "inlinefm.py")
    assert "os.path.exists(thumb_image_path)" in src
    assert "async def _fm_path(event)" in src
    assert src.count("await _fm_path(event)") >= 8


# ── untouched by design ─────────────────────────────────────────────────────

def test_zedhack_untouched():
    # size only — never read the file content here
    assert (ASSISTANT / "zedhack.py").stat().st_size == 21699


def test_themes_plugin_names_exist():
    """The themes plugin (.ث1..ث12) imports THMAT + sts_attheme[1-12] from
    zira.helpers.functions.theem — those names must exist there, otherwise
    the whole plugin fails to load on every startup (as it did before the
    restore, when it imported from the non-existent zedthon.malath.theem)."""
    import ast

    plugin = next(
        p
        for p in PLUGINS.glob("*.py")
        if "062b" in p.name and "064a" in p.name
    )
    tree = ast.parse(plugin.read_text(encoding="utf-8"))
    used = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
    theem = ast.parse(
        (ROOT / "zira" / "helpers" / "functions" / "theem.py").read_text(
            encoding="utf-8"
        )
    )
    defined = {
        n.targets[0].id
        for n in ast.walk(theem)
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
    }
    needed = {n for n in used if n == "THMAT" or n.startswith("sts_attheme")}
    assert needed, "themes plugin uses no theme names?"
    missing = needed - defined
    assert not missing, f"theem.py is missing: {sorted(missing)}"
    # the plugin must not import the non-existent zedthon module anymore
    src = plugin.read_text(encoding="utf-8")
    assert "zedthon" not in src, "themes plugin still imports zedthon"
