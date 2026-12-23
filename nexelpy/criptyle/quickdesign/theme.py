"""Default light/dark theme tokens.

QuickDesign ships a small semantic palette so a page can be themed without
writing a ``dark:`` class for every single element. Utilities that accept a
color also accept these token names::

    bg=surface  text-color=fg  border=line

Each token compiles to a CSS custom property (``var(--qd-surface)``). The
``:root`` block defines the light values (the default); ``data-theme="dark"``
swaps them for the dark values. The OS preference is intentionally ignored so
the default stays light until the page explicitly opts into dark.

``__QEdark__`` in any project file overrides the dark values::

    __QEdark__ = {"surface": "slate-18", "primary": "violet-10"}
"""

from .maps.colors import COLORS

DEFAULT_LIGHT = {
    "bg": "slate-1",
    "fg": "slate-20",
    "surface": "slate-2",
    "surface-2": "slate-3",
    "muted": "slate-10",
    "line": "slate-6",
    "primary": "blue-8",
    "primary-fg": "slate-1",
    "neu-shadow": "rgba(0,0,0,0.15)",
    "neu-highlight": "rgba(255,255,255,0.85)",
}

DEFAULT_DARK = {
    "bg": "slate-20",
    "fg": "slate-1",
    "surface": "slate-18",
    "surface-2": "slate-16",
    "muted": "slate-11",
    "line": "slate-14",
    "primary": "blue-10",
    "primary-fg": "slate-1",
    "neu-shadow": "rgba(0,0,0,0.55)",
    "neu-highlight": "rgba(255,255,255,0.06)",
}

THEME_TOKENS = {name: f"var(--qd-{name})" for name in DEFAULT_LIGHT}


def resolve_color(value: str) -> str:
    """Resolve a theme token, then a palette key, else keep the raw value."""
    if value in THEME_TOKENS:
        return THEME_TOKENS[value]
    return COLORS.get(value, value)


def _declarations(values: dict) -> str:
    return "".join(
        f"--qd-{name}:{resolve_color(str(value))};"
        for name, value in values.items()
    )


def _merge_dark(overrides) -> dict:
    dark = dict(DEFAULT_DARK)
    for key, value in (overrides or {}).items():
        name = str(key)
        if name.startswith("--qd-"):
            name = name[5:]
        dark[name] = value
    return dark


def theme_rules(overrides=None) -> list[str]:
    """Return the ``:root`` / dark-theme custom property blocks."""
    light = _declarations(DEFAULT_LIGHT)
    dark = _declarations(_merge_dark(overrides))
    return [
        f":root{{{light}color-scheme:light;}}",
        "body{background-color:var(--qd-bg);color:var(--qd-fg);}",
        f':root[data-theme="dark"]{{{dark}color-scheme:dark;}}',
    ]
