from __future__ import annotations

import os
import re
from pathlib import Path

from .errors import NtgBuildError

CLASS_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")
BAD_COLOR_RE = re.compile(r"[;{}\r\n]")
CSS_FILENAME = "ntg.css"

DEFAULT_THEME = {
    "kw": "ntg-keyword",
    "storage": "ntg-storage",
    "builtin": "ntg-builtin",
    "str": "ntg-string",
    "num": "ntg-number",
    "comment": "ntg-comment",
    "op": "ntg-operator",
    "punct": "ntg-punct",
    "name": "ntg-name",
    "def": "ntg-def",
    "class": "ntg-class",
    "call": "ntg-call",
    "param": "ntg-param",
    "attr": "ntg-attr",
    "decorator": "ntg-decorator",
    "const": "ntg-const",
    "error": "ntg-error",
    "tag": "ntg-tag",
    "doctype": "ntg-doctype",
    "entity": "ntg-entity",
    "text": "ntg-text",
    "selector": "ntg-selector",
    "property": "ntg-property",
}

DEFAULT_CLASS_COLORS = {
    "ntg-keyword": "#C586C0",
    "ntg-storage": "#569CD6",
    "ntg-builtin": "#4EC9B0",
    "ntg-string": "#CE9178",
    "ntg-number": "#B5CEA8",
    "ntg-comment": "#6A9955",
    "ntg-operator": "#D4D4D4",
    "ntg-punct": "#D4D4D4",
    "ntg-name": "#9CDCFE",
    "ntg-def": "#DCDCAA",
    "ntg-class": "#4EC9B0",
    "ntg-call": "#DCDCAA",
    "ntg-param": "#9CDCFE",
    "ntg-attr": "#F4F7F9",
    "ntg-decorator": "#DCDCAA",
    "ntg-const": "#F4F8FC",
    "ntg-error": "#FFFFFF",
    "ntg-tag": "#569CD6",
    "ntg-doctype": "#569CD6",
    "ntg-entity": "#D7BA7D",
    "ntg-text": "#D4D4D4",
    "ntg-selector": "#D7BA7D",
    "ntg-property": "#9CDCFE",
}


def parse_colors(colors):
    """Split ``{"class:color": [words]}`` into word and class maps."""
    if not colors:
        return {}, {}

    word_map = {}
    class_colors = {}
    for key, words in colors.items():
        if not isinstance(key, str) or ":" not in key:
            raise NtgBuildError(
                f"invalid color key {key!r}; expected 'class:color'"
            )
        css_class, color = key.split(":", 1)
        css_class = css_class.strip()
        color = color.strip()
        if not CLASS_RE.match(css_class):
            raise NtgBuildError(f"invalid CSS class name {css_class!r}")
        if not color or BAD_COLOR_RE.search(color):
            raise NtgBuildError(
                f"invalid CSS color {color!r} for class {css_class!r}"
            )
        if isinstance(words, str) or not isinstance(words, (list, tuple, set)):
            raise NtgBuildError(f"colors[{key!r}] must be a list of words")
        class_colors[css_class] = color
        for word in words:
            word_map[str(word)] = css_class
    return word_map, class_colors


def build_css(class_colors, include_default=True):
    merged = dict(DEFAULT_CLASS_COLORS) if include_default else {}
    if class_colors:
        merged.update(class_colors)
    return "".join(
        f".{css_class} {{ color: {color}; }}\n"
        for css_class, color in merged.items()
    )


def css_path_for(path):
    """Stylesheet path: ``ntg.css`` in the given file's own directory."""
    resolved = Path(path).resolve()
    base = resolved if resolved.is_dir() else resolved.parent
    return base / CSS_FILENAME


def css_href_for(path):
    return "/" + CSS_FILENAME


def relative_href(plugin_file, css_file):
    """Build the argument for ``x.url(...)`` pointing at ``css_file``.

    ``x.url`` uses a dot-prefix convention: one leading dot means "same
    directory as the plugin file", and each extra dot climbs one directory.
    Both paths are known at build time, so the distance is deterministic.
    """
    plugin_dir = Path(plugin_file).resolve().parent
    target = Path(css_file).resolve()
    rel = os.path.relpath(target, plugin_dir).replace(os.sep, "/")
    parts = rel.split("/")
    ups = 0
    while parts and parts[0] == "..":
        ups += 1
        parts.pop(0)
    rest = "/".join(parts)
    return "." * (ups + 1) + "/" + rest


def write_css(path, content):
    target = css_path_for(path)
    try:
        current = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        current = None
    if current != content:
        target.write_text(content, encoding="utf-8")
    return target
