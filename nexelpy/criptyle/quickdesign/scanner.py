"""Scan a NexelPy project's Python files via AST.

Collects two things from every file:

* class tokens inside ``Class="..."`` literals, and
* module-level ``__QDmacro__`` / ``__QDvar__`` tables (dict or list of dicts).

The tables are auto-discovered so users of the plugin only need to declare
them; they never have to pass them to the constructor.
"""

import ast
import os
from pathlib import Path

from .converter import split_classes
from .inputs import merge_tables

MARKER = ".nexelpy"

QD_MACRO_NAME = "__QDmacro__"
QD_VAR_NAME = "__QDvar__"
QD_DARK_NAME = "__QEdark__"

# Call names that mark a directory as owning its own QuickDesign run.
QD_CALL_NAMES = {"QuickDesign", "Quickdesign"}

# Always skipped, on top of any user-provided ignore list.
DEFAULT_IGNORE = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "env",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
}


def find_root(start) -> Path | None:
    """Walk up from ``start`` until a ``.nexelpy`` marker is found.

    Kept for backward compatibility; :func:`paths.resolve_root` no longer
    uses it because QuickDesign scans downward from the calling file.
    """
    current = Path(start).resolve()
    if current.is_file():
        current = current.parent
    while True:
        if (current / MARKER).exists():
            return current
        if current == current.parent:
            return None
        current = current.parent


def _calls_quickdesign(py_file: Path) -> bool:
    """True if ``py_file`` contains a ``QuickDesign(...)`` call (AST, not text)."""
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8-sig"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id in QD_CALL_NAMES:
            return True
        if isinstance(func, ast.Attribute) and func.attr in QD_CALL_NAMES:
            return True
    return False


def _nested_qd_dirs(root: Path, ignore_dirs) -> set[Path]:
    """Subdirectories (below ``root``) that own their own QuickDesign run."""
    ignore = set(ignore_dirs or ()) | DEFAULT_IGNORE
    root = Path(root).resolve()
    nested: set[Path] = set()
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath).resolve()
        dirnames[:] = [d for d in dirnames if d not in ignore]
        if current == root:
            continue
        for name in filenames:
            if name.endswith(".py") and _calls_quickdesign(current / name):
                nested.add(current)
                break
    return nested


def iter_python_files(root: Path, ignore_dirs, skip_dirs=None):
    ignore = set(ignore_dirs or ()) | DEFAULT_IGNORE
    root = Path(root)
    skip = {Path(p).resolve() for p in (skip_dirs or ())}
    for path in sorted(root.rglob("*.py")):
        parts = path.relative_to(root).parts[:-1]
        if any(part in ignore for part in parts):
            continue
        if skip and any(parent in skip for parent in path.parents):
            continue
        yield path


def _parse(source: str, filename: str):
    try:
        return ast.parse(source, filename=filename)
    except SyntaxError:
        return None


def _is_class_attribute_target(target):
    """True for ``something.attribute["class"]`` (case-insensitive key)."""
    if not isinstance(target, ast.Subscript):
        return False
    owner = target.value
    if not (isinstance(owner, ast.Attribute) and owner.attr == "attribute"):
        return False
    key = target.slice
    return (
        isinstance(key, ast.Constant)
        and isinstance(key.value, str)
        and key.value.lower() == "class"
    )


def _string_literal(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _class_tokens(tree):
    literals = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                if keyword.arg != "Class":
                    continue
                value = keyword.value
                text = _string_literal(value)
                if text is not None:
                    literals.append((value.lineno, value.col_offset, text))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if not _is_class_attribute_target(target):
                    continue
                text = _string_literal(node.value)
                if text is not None:
                    literals.append(
                        (node.value.lineno, node.value.col_offset, text)
                    )
        elif isinstance(node, ast.AnnAssign):
            if node.value is None or not _is_class_attribute_target(node.target):
                continue
            text = _string_literal(node.value)
            if text is not None:
                literals.append(
                    (node.value.lineno, node.value.col_offset, text)
                )

    found = []
    seen = set()
    for _line, _col, raw in sorted(literals):
        for token in split_classes(raw):
            if token not in seen:
                seen.add(token)
                found.append(token)
    return found


def _table_assignments(tree):
    nodes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in (
                    QD_MACRO_NAME,
                    QD_VAR_NAME,
                    QD_DARK_NAME,
                ):
                    nodes.append((node.lineno, target.id, node.value))
        elif isinstance(node, ast.AnnAssign):
            target = node.target
            if (
                isinstance(target, ast.Name)
                and target.id in (QD_MACRO_NAME, QD_VAR_NAME, QD_DARK_NAME)
                and node.value is not None
            ):
                nodes.append((node.lineno, target.id, node.value))

    nodes.sort(key=lambda item: item[0])
    macros = {}
    variables = {}
    dark = {}
    for _line, name, value_node in nodes:
        try:
            value = ast.literal_eval(value_node)
        except (ValueError, SyntaxError):
            continue
        if name == QD_MACRO_NAME:
            target = macros
        elif name == QD_DARK_NAME:
            target = dark
        else:
            target = variables
        try:
            target.update(merge_tables(value, name))
        except TypeError:
            continue
    return macros, variables, dark


def scan_source(source: str, filename: str = "<unknown>"):
    """Return ``(class_tokens, macros, variables, dark)`` for one source."""
    tree = _parse(source, filename)
    if tree is None:
        return [], {}, {}, {}
    macros, variables, dark = _table_assignments(tree)
    return _class_tokens(tree), macros, variables, dark


def extract_classes_from_source(source: str, filename: str = "<unknown>"):
    """Return class tokens in source order from ``Class="..."`` literals."""
    return scan_source(source, filename)[0]


def extract_tables_from_source(source: str, filename: str = "<unknown>"):
    """Return ``(macros, variables)`` declared in one source string."""
    _tokens, macros, variables, _dark = scan_source(source, filename)
    return macros, variables


def _read(path: Path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def extract_classes_from_file(path: Path):
    source = _read(path)
    return [] if source is None else extract_classes_from_source(source, str(path))


def extract_tables_from_file(path: Path):
    source = _read(path)
    if source is None:
        return {}, {}
    return extract_tables_from_source(source, str(path))


def scan_project_with_tables(root: Path, ignore_dirs=None):
    """Return ``(class_tokens, macros, variables, dark)`` for the project."""
    classes = []
    seen = set()
    macros = {}
    variables = {}
    dark = {}
    skip_dirs = _nested_qd_dirs(root, ignore_dirs)
    for path in iter_python_files(root, ignore_dirs, skip_dirs=skip_dirs):
        source = _read(path)
        if source is None:
            continue
        tokens, file_macros, file_variables, file_dark = scan_source(
            source, str(path)
        )
        for token in tokens:
            if token not in seen:
                seen.add(token)
                classes.append(token)
        macros.update(file_macros)
        variables.update(file_variables)
        dark.update(file_dark)
    return classes, macros, variables, dark


def scan_project(root: Path, ignore_dirs=None):
    """Collect every class token used across the project, in source order."""
    return scan_project_with_tables(root, ignore_dirs)[0]
