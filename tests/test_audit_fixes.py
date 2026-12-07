# -*- coding: utf-8 -*-
"""Regression tests for the OpenCode audit fixes (IMPORTANT + NOTES).

Everything here is static: command patterns are collected from the AST,
Config attributes from the AST of ``sample_config.py``, and the client /
decorator fixes from guarded string checks. No test logs in to Telegram,
touches the network, or touches the live database.
"""

import ast
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS_DIRS = (ROOT / "zira" / "plugins", ROOT / "zira" / "assistant")

# Config attributes the code reads (Config.BADCAT etc.). They must exist as
# class-level assignments in sample_config.py's Config class.
REQUIRED_CONFIG_ATTRS = {
    "BADCAT",
    "OLDZED",
    "COMMAND_HAND_LER",
    "SUDO_COMMAND_HAND_LER",
    "PRIVATE_GROUP_BOT_API_ID",
    "OWNER_ID",
    "TMP_DOWNLOAD_DIRECTORY",
    "TEMP_DIR",
    "THUMB_IMAGE",
    "SPAMWATCH_API",
    "NO_LOAD",
    "ALIVE_NAME",
    "TG_BOT_USERNAME",
    "TZ",
}


def _collect_command_patterns():
    """(pattern, file) for every zed_cmd/bot_cmd pattern= string literal."""
    found = []
    for directory in PLUGINS_DIRS:
        for path in sorted(directory.glob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                if not (
                    isinstance(func, ast.Attribute)
                    and func.attr in ("zed_cmd", "bot_cmd")
                ):
                    continue
                for kw in node.keywords:
                    if kw.arg == "pattern" and isinstance(
                        kw.value, ast.Constant
                    ):
                        if isinstance(kw.value.value, str):
                            found.append((kw.value.value, str(path)))
    return found


def _find_duplicate_patterns(patterns):
    """pattern -> sorted list of files, for patterns registered more than once."""
    counts = Counter(pattern for pattern, _ in patterns)
    by_pattern = {}
    for pattern, path in patterns:
        by_pattern.setdefault(pattern, set()).add(path)
    return {
        pattern: sorted(by_pattern[pattern])
        for pattern, count in counts.items()
        if count > 1
    }


def _config_class_attrs():
    """Attribute names assigned at class level in sample_config.Config."""
    tree = ast.parse((ROOT / "sample_config.py").read_text(encoding="utf-8"))
    attrs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "Config":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign):
                    for target in sub.targets:
                        if isinstance(target, ast.Name):
                            attrs.add(target.id)
                elif isinstance(sub, ast.AnnAssign) and isinstance(
                    sub.target, ast.Name
                ):
                    attrs.add(sub.target.id)
    return attrs


def test_command_patterns_compile():
    bad = []
    for pattern, path in _collect_command_patterns():
        try:
            re.compile(pattern)
        except re.error as exc:
            bad.append(f"{path}: {pattern!r} ({exc})")
    assert not bad, "patterns that do not compile:\n" + "\n".join(bad)


def test_command_patterns_have_no_arabic_letter_escape():
    # I-08 class: a backslash in front of a non-ASCII letter (e.g. `\ع`)
    # is a literal letter, not the intended `\s` — it silently breaks the
    # command's separator.
    bad = [
        f"{path}: {pattern!r}"
        for pattern, path in _collect_command_patterns()
        if re.search(r"\\[^\x00-\x7f]", pattern)
    ]
    assert not bad, "patterns with a non-ASCII regex escape:\n" + "\n".join(bad)


def test_duplicate_pattern_detection_finds_duplicates():
    dupes = _find_duplicate_patterns(
        [
            (r"يوت(?:\s|$)([\s\S]*)", "a.py"),
            (r"يوت(?:\s|$)([\s\S]*)", "b.py"),
            (r"بحث(?:\s|$)([\s\S]*)", "a.py"),
        ]
    )
    assert list(dupes) == [r"يوت(?:\s|$)([\s\S]*)"]
    assert dupes[r"يوت(?:\s|$)([\s\S]*)"] == ["a.py", "b.py"]


def test_duplicate_pattern_detection_runs_on_real_tree():
    # Detection only: duplicates are left in place by design (removing a
    # command is forbidden), so this asserts the scan works, not that the
    # tree is duplicate-free.
    assert isinstance(_find_duplicate_patterns(_collect_command_patterns()), dict)


def test_required_config_attributes_exist():
    missing = REQUIRED_CONFIG_ATTRS - _config_class_attrs()
    assert not missing, f"Config attributes read by the code but not defined: {sorted(missing)}"


def _method_span(text, start_marker, end_marker):
    start = text.index(start_marker)
    end = text.index(end_marker, start)
    return text[start:end]


def test_bot_cmd_registers_wrapper_not_func():
    # I-01: bot_cmd used to register the raw func, losing local error handling.
    text = (ROOT / "zira" / "core" / "client.py").read_text(encoding="utf-8")
    span = _method_span(text, "def bot_cmd", "async def get_traceback")
    assert "add_event_handler(wrapper" in span
    assert "add_event_handler(func" not in span


def test_zed_cmd_registers_wrapper_not_func():
    # I-20: same class of bug in zed_cmd's pattern=None branch.
    text = (ROOT / "zira" / "core" / "client.py").read_text(encoding="utf-8")
    span = _method_span(text, "def zed_cmd", "def bot_cmd")
    assert "add_event_handler(func" not in span


def test_errors_handler_condition_not_inverted():
    # I-02: the old `!= 0` returned exactly when a log group existed.
    text = (ROOT / "zira" / "utils" / "decorators.py").read_text(encoding="utf-8")
    assert "if Config.PRIVATE_GROUP_BOT_API_ID == 0:" in text


def test_traceback_uses_modern_format_exception():
    # I-03: the etype=/value=/tb= kwargs were removed in Python 3.10+.
    text = (ROOT / "zira" / "core" / "client.py").read_text(encoding="utf-8")
    span = _method_span(text, "async def get_traceback", "def _kill_running_processes")
    assert "traceback.format_exception(exc)" in span
    assert "etype=" not in span


def test_flood_alert_guards_undefined_message():
    # I-05/I-06: fa_msg was undefined when BOTLOG is off; remove() could KeyError.
    text = (ROOT / "zira" / "assistant" / "bot_pms.py").read_text(encoding="utf-8")
    assert "fa_msg = None" in text
    assert "FloodConfig.BANNED_USERS.discard(" in text


def test_secret_handler_guards_missing_user():
    # I-07: None.isdigit() crash and a scalar passed to GetUsersRequest.
    # GetUsersRequest is replaced by zedub.get_entity (I-07 fix).
    text = (ROOT / "zira" / "assistant" / "secret.py").read_text(encoding="utf-8")
    assert "if not uzerid:" in text
    assert "GetUsersRequest" not in text
    assert "get_entity" in text


def test_ytdl_download_guards_present():
    # I-19: playlist guard, size cap, timeout/retries, temp cleanup.
    utube = (ROOT / "zira" / "helpers" / "functions" / "utube.py").read_text(
        encoding="utf-8"
    )
    assert '"noplaylist": True' in utube
    assert '"max_filesize": MAX_YT_FILESIZE' in utube
    assert '"socket_timeout": YT_SOCKET_TIMEOUT' in utube
    iytdl = (ROOT / "zira" / "assistant" / "iytdl.py").read_text(encoding="utf-8")
    assert "_is_playlist_url(" in iytdl
    assert "_cleanup_temp_dir(" in iytdl
    assert "MAX_YT_FILESIZE" in iytdl


def test_plugin_loader_fails_fast_on_zero_plugins():
    # I-16: starting with zero loaded plugins used to look alive while dead.
    # load_plugins returns (success, failure); startup_process in __main__
    # logs critical + exits on zero and reports failed names to the owner.
    text = (ROOT / "zira" / "utils" / "startup.py").read_text(encoding="utf-8")
    assert "return success, failure" in text
    main = (ROOT / "zira" / "__main__.py").read_text(encoding="utf-8")
    assert "plugins_ok + assistant_ok == 0" in main
    assert "LOGS.critical" in main
    assert "sys.exit(1)" in main
    assert "failed_plugins" in main


def test_global_caches_are_bounded():
    # N-05: the module-level caches in zira/plugins/__init__.py are capped.
    text = (ROOT / "zira" / "plugins" / "__init__.py").read_text(encoding="utf-8")
    assert "PMMESSAGE_CACHE = _BoundedCache()" in text
    assert "PM_START = _BoundedList()" in text
