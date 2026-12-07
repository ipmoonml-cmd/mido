# -*- coding: utf-8 -*-
"""Plugin registry checks (I-18): the command patterns declared across
zira/plugins + zira/assistant must be well-formed and unique, and every
Config.X they read must exist in sample_config.py.

Static only: patterns and Config reads are collected from the AST, nothing
is imported from zira and nothing connects to Telegram.
"""

import ast
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS_DIRS = (ROOT / "zira" / "plugins", ROOT / "zira" / "assistant")

# Duplicates that exist on purpose and must NOT be "fixed" by deleting a
# command (deletions are forbidden):
# - `.اخفاء` is registered identically in the admin plugin and in urltools
#   (hide-link); the user ordered the admin name kept as-is.
# - `ftoi$` is registered twice in تحويل الصيغ.py (two on_file_to_photo
#   handlers); the second definition wins at runtime.
KNOWN_DUPLICATE_PATTERNS = {
    r"اخفاء(?:\s|$)([\s\S]*)",
    "ftoi$",
}


def _eval_str(node):
    """Best-effort static value of a pattern expression (literal, + concat)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _eval_str(node.left), _eval_str(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def _collect_patterns():
    """(pattern, file) for every zed_cmd/bot_cmd registration."""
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
                pattern = None
                for kw in node.keywords:
                    if kw.arg == "pattern":
                        pattern = _eval_str(kw.value)
                if pattern is None and node.args:
                    pattern = _eval_str(node.args[0])
                if pattern is not None:
                    found.append((pattern, str(path)))
    return found


def _collect_config_reads():
    """Config.<attr> names read anywhere in the plugin trees."""
    reads = set()
    for directory in PLUGINS_DIRS:
        for path in sorted(directory.glob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "Config"
                ):
                    reads.add(node.attr)
    return reads


def _config_class_attrs():
    """Attribute names assigned in sample_config.Config (incl. nested
    blocks: OWNER_ID is assigned inside a try/except)."""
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


def test_registry_has_patterns():
    assert _collect_patterns(), "no command patterns found — the scan is broken"


def test_every_pattern_compiles():
    bad = []
    for pattern, path in _collect_patterns():
        try:
            re.compile(pattern)
        except re.error as exc:
            bad.append(f"{path}: {pattern!r} ({exc})")
    assert not bad, "patterns that do not compile:\n" + "\n".join(bad)


def test_no_new_duplicate_patterns():
    counts = Counter(pattern for pattern, _ in _collect_patterns())
    unexpected = {
        pattern: count
        for pattern, count in counts.items()
        if count > 1 and pattern not in KNOWN_DUPLICATE_PATTERNS
    }
    assert not unexpected, (
        "duplicate command patterns (beyond the known ones kept on purpose):\n"
        + "\n".join(
            f"{count}x {pattern!r}" for pattern, count in sorted(unexpected.items())
        )
    )


def test_every_config_attribute_used_is_defined():
    missing = _collect_config_reads() - _config_class_attrs()
    assert not missing, (
        "Config attributes read by plugins but not defined in sample_config.py: "
        + ", ".join(sorted(missing))
    )
