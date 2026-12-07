# -*- coding: utf-8 -*-
"""Merge regression checks (2026-12-08: Mido + ZED + ZThon into Mido).

Static only: every check parses files with ``ast`` or reads bytes — nothing
is imported from zira and nothing connects to Telegram.

Covers:
- the 21 plugin files ported by the merge exist and parse cleanly;
- the ported commands are actually registered (pattern= present);
- no ported file still imports ZED's ``userbot.*`` namespace;
- ``zedhack.py`` is untouched (21,699 bytes);
- ``theem.py`` defines every name the themes plugin needs.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "zira" / "plugins"
THEEM = ROOT / "zira" / "helpers" / "functions" / "theem.py"

# file stem -> commands the merge claims it adds (pattern text, not regex).
PORTED = {
    "ترجمه": ["ترجمه", "trt"],
    "فيلم": ["فيلم"],
    "فلم": ["فلم"],
    "رموز": ["رموز"],
    "نبذات": ["انكلش"],
    "تشفير": ["ترميز", "تشفير"],
    "حاسبه": ["حاسبه", "م23"],
    "مده": ["مده", "المده"],
    "زخرفه ارقام": ["زخرفه1", "زخرفه16"],
    "خلفيات": ["م31", "خلفيات1", "خلفيات2"],
    "متحركات زد": ["م20", "متحركات تمبلر"],
    "قوائم زد": ["م21", "م22", "م30"],
    "الملفات": ["احصائيات الكروب", "احصائيات العضو"],
    "النشر التلقائي": ["نشر_تلقائي", "ايقاف_النشر"],
    "ازرار": ["كول", "كوول"],
    "الادمن مؤقت": ["اكتم", "احظر"],
    "شرح": ["شرح", "المراكز"],
    "افاتار": ["افاتار"],
    "احصائيات المجموعه": ["الاحصائيات"],
    "تسليه زد": ["gangasta", "الارض", "اقمار", "موسيقى", "thack"],
    "افتارات": ["حالات", "ستوري انمي", "رقيه", "غنيلي", "شعر", "ميمز", "بنات"],
}


def _parse(path):
    return ast.parse(path.read_text(encoding="utf-8"))


def test_ported_files_exist_and_parse():
    for stem in PORTED:
        path = PLUGINS / f"{stem}.py"
        assert path.is_file(), f"merged plugin missing: {stem}.py"
        _parse(path)  # raises SyntaxError on bad syntax


def test_ported_commands_registered():
    for stem, commands in PORTED.items():
        src = (PLUGINS / f"{stem}.py").read_text(encoding="utf-8")
        for cmd in commands:
            assert cmd in src, f"{stem}.py does not register .{cmd}"


def test_factory_commands_registered():
    """خلفيات.py and متحركات زد.py register .و1-.و20/.ب1-.ب20 and
    .ت1-.ت7/.ش1-.ش7/.ح1-.ح7/.ك1-.ك7 via factory loops — the literal
    command names never appear, so verify the factory calls instead."""
    walls = (PLUGINS / "خلفيات.py").read_text(encoding="utf-8")
    assert '_register_wallpaper(f"و{_i}"' in walls
    assert '_register_wallpaper(f"ب{_i}"' in walls
    assert "WALLPAPERS_BOYS" in walls and "WALLPAPERS_GIRLS" in walls
    anims = (PLUGINS / "متحركات زد.py").read_text(encoding="utf-8")
    assert "pattern=rf\"{cmd}$\"" in anims
    for prefix, count in (("ت", 7), ("ش", 7), ("ح", 7), ("ك", 7)):
        assert f'"{prefix}", {count}' in anims, (
            f"متحركات زد.py missing .{prefix}1-.{prefix}{count} factory"
        )


def test_ported_files_use_mido_imports():
    for stem in PORTED:
        src = (PLUGINS / f"{stem}.py").read_text(encoding="utf-8")
        assert "from userbot" not in src, f"{stem}.py still imports userbot.*"
        assert "import userbot" not in src, f"{stem}.py still imports userbot"
        assert "from zedthon" not in src, f"{stem}.py still imports zedthon.*"
        assert "zedub.zed_cmd" in src or "zedub.bot_cmd" in src, (
            f"{stem}.py does not use Mido decorators"
        )


def test_zedhack_untouched():
    path = ROOT / "zira" / "assistant" / "zedhack.py"
    assert path.stat().st_size == 21699, (
        f"zedhack.py changed size: {path.stat().st_size} != 21699"
    )


def test_theem_defines_all_theme_names():
    plugin = next(
        p
        for p in PLUGINS.glob("*.py")
        if "062b" in p.name and "064a" in p.name
    )
    tree = _parse(plugin)
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    theem = _parse(THEEM)
    defined = {
        n.targets[0].id
        for n in ast.walk(theem)
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
    }
    needed = {
        n
        for n in used
        if n in ("THMAT", "FANAN", "ZL")
        or n.startswith(("sts_attheme", "sts_fanan"))
    }
    assert needed, "themes plugin uses no theme names?"
    assert not needed - defined, f"theem.py missing: {sorted(needed - defined)}"


def test_no_duplicate_patterns_among_ported():
    """Ported files must not register the same raw pattern twice."""
    seen = {}
    for stem in PORTED:
        tree = _parse(PLUGINS / f"{stem}.py")
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "pattern":
                # f-string / variable patterns can't be evaluated statically
                if not isinstance(node.value, ast.Constant):
                    continue
                pat = node.value.value
                assert pat not in seen, (
                    f"duplicate pattern {pat!r} in {stem}.py and {seen[pat]}"
                )
                seen[pat] = stem
