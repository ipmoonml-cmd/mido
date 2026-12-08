# -*- coding: utf-8 -*-
"""Full-merge checks (Dec 2026): ZED + ZThon ported into Mido in the second
merge round — dangerous, Heroku, service-dependent, relays, broken upstream,
SQL helpers, CLIs, BotFather, and the remaining-plugin sweep.

Static only: files are AST-parsed, nothing is imported from zira and nothing
connects to Telegram.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "zira" / "plugins"
ASSISTANT = ROOT / "zira" / "assistant"
SQL = ROOT / "zira" / "sql_helper"
TOOLS = ROOT / "tools"

# Files the full-merge round added (plain-Arabic names as written on disk).
EXPECTED_PLUGIN_FILES = [
    # Worker 1 — dangerous / BotFather
    "الاعدادات.py",
    "قائمة الازعاج.py",
    "الحساب.py",
    "بوت فاذر.py",
    "malak.py",
    # Worker 2 — Heroku / service-dependent
    "هيروكو.py",
    "تحديث البوت.py",
    "تسليه3.py",
    "كورونا.py",
    "بينترست.py",
    "الكيثاب.py",
    # Worker 3 — third-party-bot relays + broken upstream
    "انستا.py",
    "تيك توك.py",
    "فيس بوك.py",
    "تويتر.py",
    "ساوند كلاود.py",
    "قرآن كريم.py",
    "كتب وروايات.py",
    "مواقيت الصلاة.py",
    "حالات واتس.py",
    "سناب شات.py",
    "لايكي.py",
    "انمي بنات.py",
    "انمي ولد.py",
    "جوجل بلاي.py",
    "سبام.py",
    "زغرفه.py",
    "اقتباس.py",
]

EXPECTED_SQL_FILES = [
    "alocks_sql.py",
    "lydia_ai_sql.py",
    "fsub_sql.py",
    "chatbot_sql.py",
    "gdrive_sql.py",
    "gmute_sql.py",
    "google_drive_sql.py",
    "nsfw_sql.py",
    "openaiconfig_sql.py",
    "snip_sql.py",
    "tede_chatbot_sql.py",
]

EXPECTED_TOOL_FILES = ["cmrudl.py", "stringsetup.py", "ssgen.py"]

# A sample of command patterns the full merge must have registered. The
# dangerous ones are asserted by pattern on purpose: they were ported on the
# user's explicit order, and this test pins that they are present (so a
# future "cleanup" cannot silently drop them without failing the suite).
EXPECTED_PATTERNS = [
    "فرمته",  # الاعدادات.py — rm -rf *
    "الفارات",  # الاعدادات.py — raw env dump
    "a2c",  # الحساب.py — fake-phone contact add
    "قائمة الازعاج",  # قائمة الازعاج.py
    "انلاين تفعيل",  # بوت فاذر.py
    "استخدامي",  # هيروكو.py
    "تحديث البوت",  # تحديث البوت.py
    "deploy",  # تسليه3.py
    "كورونا",  # كورونا.py
    "ترست",  # بينترست.py
    "كومنت",  # الكيثاب.py
    "انستا",  # انستا.py relay
    "تيكتوك",  # تيك توك.py relay
    "فيسبوك",  # فيس بوك.py relay
    "تويتر",  # تويتر.py relay
    "ساوند",  # ساوند كلاود.py relay
    "قرآن",  # قرآن كريم.py relay
    "رواية",  # كتب وروايات.py relay
    "صلوات",  # مواقيت الصلاة.py relay
    "سناب",  # سناب شات.py relay
    "لايكي",  # لايكي.py relay
    "app",  # جوجل بلاي.py
    "بسبام",  # سبام.py
    "q",  # اقتباس.py
]


def _eval_str(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _eval_str(node.left), _eval_str(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def _collect_patterns():
    found = []
    for directory in (PLUGINS, ASSISTANT):
        for path in sorted(directory.glob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                # Modern style: @zedub.zed_cmd(pattern=...) / @zedub.bot_cmd(...)
                # Legacy ZED style (still supported by Mido's loader, which
                # injects bot/admin_cmd/sudo_cmd): @bot.on(admin_cmd(pattern=...))
                is_modern = isinstance(func, ast.Attribute) and func.attr in (
                    "zed_cmd",
                    "bot_cmd",
                )
                is_legacy = isinstance(func, ast.Name) and func.id in (
                    "admin_cmd",
                    "sudo_cmd",
                )
                if not (is_modern or is_legacy):
                    continue
                for kw in node.keywords:
                    if kw.arg == "pattern":
                        pattern = _eval_str(kw.value)
                        if pattern is not None:
                            found.append(pattern)
    return found


def test_full_merge_files_exist():
    missing = [f for f in EXPECTED_PLUGIN_FILES if not (PLUGINS / f).exists()]
    assert not missing, f"full-merge plugin files missing: {missing}"
    missing_sql = [f for f in EXPECTED_SQL_FILES if not (SQL / f).exists()]
    assert not missing_sql, f"full-merge SQL files missing: {missing_sql}"
    missing_tools = [f for f in EXPECTED_TOOL_FILES if not (TOOLS / f).exists()]
    assert not missing_tools, f"full-merge CLI files missing: {missing_tools}"
    assert (ASSISTANT / "repo.py").exists(), "assistant repo.py missing"


def test_full_merge_files_parse():
    bad = []
    for directory in (PLUGINS, ASSISTANT, SQL, TOOLS):
        for path in sorted(directory.glob("*.py")):
            try:
                ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError) as exc:
                bad.append(f"{path.relative_to(ROOT)}: {exc}")
    assert not bad, "files that fail to parse:\n" + "\n".join(bad)


def test_full_merge_patterns_registered():
    patterns = _collect_patterns()
    joined = "\n".join(patterns)
    missing = [p for p in EXPECTED_PATTERNS if p not in joined]
    assert not missing, f"full-merge patterns not registered: {missing}"


def test_full_merge_no_resolved_collision_returned():
    """The three identical patterns the registry test caught during
    reconciliation must each be registered exactly once:
    - jio$ lives in تسليه زد.py (تسليه3.py copy removed)
    - تويت$ lives in افتارات.py (تويتر.py relay copy removed)
    - المحظورين$ lives in assistant/botcontrols.py (global-ban copy removed)
    """
    from collections import Counter

    counts = Counter(_collect_patterns())
    for pattern in ("jio$", "تويت$", "المحظورين$"):
        assert counts.get(pattern, 0) == 1, f"{pattern!r} registered {counts.get(pattern, 0)}x"


def test_full_merge_zedhack_untouched():
    assert (ASSISTANT / "zedhack.py").stat().st_size == 21699


def test_full_merge_botfather_not_auto_run():
    """بوت فاذر.py must only run on its commands: no startup hook, no
    import-time BotFather call. (It uses the legacy admin_cmd/sudo_cmd
    style, which Mido's loader still supports — see test above.)"""
    text = (PLUGINS / "بوت فاذر.py").read_text(encoding="utf-8")
    assert "admin_cmd" in text or "zed_cmd" in text
    assert "setup_bot" not in text
    assert "__main__" not in text


def test_full_merge_malak_auto_install_present():
    """malak.py (remote-code auto-install from a channel) was ported verbatim
    on the user's explicit order — pin its presence and its install hook."""
    text = (PLUGINS / "malak.py").read_text(encoding="utf-8")
    assert "ZELZAL_A" in text
    assert "load_module" in text


def test_full_merge_time_trigger_gap_closed():
    """ZED's .الصوره تلقائي trigger (flagged missing by the sweep worker)."""
    import re

    text = next(PLUGINS.glob("#U0627#U0644#U0648#U0642#U062a#U064a.py")).read_text(
        encoding="utf-8"
    )
    assert "الصوره تلقائي" in text
    m = re.search(r'PAUTO = gvarstatus\("Z_PAUTO"\) or "([^"]+)"', text)
    assert m and "الصوره تلقائي" in m.group(1)


def test_full_merge_requirements_pinned():
    reqs = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    for pkg in ("covid==", "pyquery==", "heroku3==", "PyGithub=="):
        assert pkg in reqs, f"{pkg} missing from requirements.txt"
