"""``inherit`` / ``no-inherit`` helpers.

``inherit=bg|text-color|m`` sets the matching CSS properties to ``inherit``;
``no-inherit=...`` sets them to ``initial``. ``*`` means every property via the
CSS ``all`` shorthand.
"""

from .maps.utilities import UTILITIES

# Properties that actually inherit in CSS. ``all:initial`` would also reset
# non-inherited properties such as ``display`` (turning an ``h1`` into an
# inline element), so ``*``/``all`` means these properties only.
INHERITED_PROPERTIES = [
    "font",
    "color",
    "line-height",
    "letter-spacing",
    "word-spacing",
    "text-align",
    "text-align-last",
    "text-indent",
    "text-transform",
    "text-shadow",
    "text-rendering",
    "white-space",
    "word-break",
    "overflow-wrap",
    "text-wrap",
    "hyphens",
    "tab-size",
    "list-style",
    "visibility",
    "cursor",
    "quotes",
    "caret-color",
    "accent-color",
    "text-decoration-color",
    "text-underline-position",
    "text-decoration-thickness",
    "font-feature-settings",
    "font-variant-numeric",
    "font-kerning",
    "border-collapse",
    "border-spacing",
    "caption-side",
    "empty-cells",
]


def properties_for(name: str):
    """Return the CSS property names a utility writes to (best effort)."""
    spec = UTILITIES.get(name)
    if not spec:
        return []
    kind = spec[0]

    if kind in ("color", "size", "raw"):
        return [spec[1]]
    if kind == "multi":
        return list(spec[1])
    if kind == "border":
        prefix = spec[1]
        if prefix == "border-x":
            return ["border-left", "border-right"]
        if prefix == "border-y":
            return ["border-top", "border-bottom"]
        return [prefix]
    if kind == "border-prop":
        return list(spec[1]) if isinstance(spec[1], tuple) else [spec[1]]
    if kind == "shadow-part":
        return ["box-shadow" if spec[1].startswith("--qd-shadow")
                else "text-shadow"]
    if kind == "shadow":
        return ["box-shadow"]
    if kind == "text-shadow":
        return ["text-shadow"]
    if kind == "valign":
        return ["vertical-align"]
    if kind == "text-align":
        return ["text-align", "vertical-align"]
    if kind == "gradient":
        return [spec[1]]
    if kind in ("rotate", "rotate-axis"):
        return ["rotate"]
    if kind == "scale":
        return ["scale"]
    if kind == "translate":
        return ["translate"]
    if kind == "skew":
        return ["transform"]
    if kind == "list":
        return ["list-style"]
    if kind == "list-img":
        return ["list-style-image"]
    if kind == "bg-img-url":
        return ["background-image"]
    if kind == "filter":
        return ["filter"]
    if kind == "backdrop-filter":
        return ["backdrop-filter"]
    if kind == "inset":
        return ["inset"]
    if kind == "inset-axis":
        return ["left", "right"] if spec[1] == "x" else ["top", "bottom"]
    if kind == "isolate":
        return ["isolation"]
    if kind == "object":
        return ["object-fit", "object-position"]
    if kind == "clip":
        return ["clip-path"]
    if kind == "ring":
        return ["box-shadow"]
    if kind == "border-spacing":
        return ["border-spacing"]
    if kind == "flex-dir":
        return ["flex-direction"]
    if kind == "flex-wrap":
        return ["flex-wrap"]
    if kind == "flex-flow":
        return ["flex-flow"]
    if kind == "flex-short":
        return ["flex"]
    if kind == "justify":
        return ["justify-content"]
    if kind == "content":
        return ["align-content"]
    if kind == "align":
        return [spec[1]]
    if kind == "text-decoration":
        return ["text-decoration"]
    if kind == "text-underline":
        return [
            "text-decoration-line",
            "text-underline-position",
            "text-decoration-color",
            "text-underline-offset",
        ]
    if kind == "text-short":
        return [
            "font-size",
            "color",
            "font-weight",
            "font-style",
            "line-height",
            "font-family",
        ]
    if kind == "truncate":
        return ["overflow", "text-overflow", "white-space"]
    if kind == "clamp":
        return ["display", "-webkit-line-clamp", "overflow"]
    if kind == "columns":
        return ["columns"]
    if kind == "text-gradient":
        return ["background-image", "color"]
    if kind == "border-gradient":
        return ["border", "background-image"]
    if kind == "container":
        return ["width", "max-width", "margin-left", "margin-right"]
    return []


def inherit_body(value: str, mode: str):
    """Build declarations for ``inherit`` (mode=inherit) / ``no-inherit``."""
    value = value.strip()
    if value in ("*", "all"):
        return "".join(f"{prop}:{mode};" for prop in INHERITED_PROPERTIES)

    properties = []
    seen = set()
    for name in (part.strip() for part in value.split("|") if part.strip()):
        for prop in properties_for(name):
            if prop not in seen:
                seen.add(prop)
                properties.append(prop)

    if not properties:
        return None
    return "".join(f"{prop}:{mode};" for prop in properties)
