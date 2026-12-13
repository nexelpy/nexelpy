"""Utility registry: the words before ``=`` in a class token.

This is the single place that decides which utility names exist and how each
one is interpreted. ``converter.resolve_body`` reads ``UTILITIES`` from here, so
adding, renaming or re-typing a utility only requires editing this module.

Kind reference
--------------
* "color"      value -> color property (palette lookup)
* "size"       value -> size property (raw)
* "raw"        value -> arbitrary property (raw, dash -> space)
* "multi"      raw value copied into several properties (``mx``, ``py``, ...)
* "dual"       color if the value looks like a color, otherwise raw size
* "shadow"     color / length / compact list -> ``box-shadow``
* "container"  centered container width
* "flex"       flex row / column layout
"""

# --- color receivers -------------------------------------------------------
COLOR_UTILITIES = {
    "bg": "background-color",
    "text": "color",
    "fill": "fill",
    "stroke": "stroke",
    "caret": "caret-color",
    "accent": "accent-color",
}

# --- size receivers --------------------------------------------------------
SIZE_UTILITIES = {
    "w": "width",
    "h": "height",
    "mw": "max-width",
    "mh": "max-height",
    "min-w": "min-width",
    "min-h": "min-height",
    "m": "margin",
    "mt": "margin-top",
    "mr": "margin-right",
    "mb": "margin-bottom",
    "ml": "margin-left",
    "p": "padding",
    "pt": "padding-top",
    "pr": "padding-right",
    "pb": "padding-bottom",
    "pl": "padding-left",
    "radius": "border-radius",
    "outline-offset": "outline-offset",
    "gap": "gap",
    "gap-x": "column-gap",
    "gap-y": "row-gap",
    "top": "top",
    "right": "right",
    "bottom": "bottom",
    "left": "left",
}

# --- shorthands that fan out to several properties -------------------------
MULTI_UTILITIES = {
    "mx": ("margin-left", "margin-right"),
    "my": ("margin-top", "margin-bottom"),
    "px": ("padding-left", "padding-right"),
    "py": ("padding-top", "padding-bottom"),
}

# --- border-like utilities (color / width / compact width|style|color) ------
BORDER_UTILITIES = {
    "border": "border",
    "border-t": "border-top",
    "border-r": "border-right",
    "border-b": "border-bottom",
    "border-l": "border-left",
    "border-x": "border-x",
    "border-y": "border-y",
    "outline": "outline",
}

# --- single-property border/outline utilities ------------------------------
# Deterministic building blocks for composing a border from several classes,
# e.g. ``border-width=1px border-color=line``.
BORDER_PROP_UTILITIES = {
    "border-width": "border-width",
    "border-style": "border-style",
    "border-color": "border-color",
    "outline-width": "outline-width",
    "outline-style": "outline-style",
    "outline-color": "outline-color",
}

_BORDER_SIDES = {
    "t": ("border-top",),
    "r": ("border-right",),
    "b": ("border-bottom",),
    "l": ("border-left",),
    "x": ("border-left", "border-right"),
    "y": ("border-top", "border-bottom"),
}
for _side, _props in _BORDER_SIDES.items():
    for _part in ("width", "style", "color"):
        _names = tuple(f"{prop}-{_part}" for prop in _props)
        _spec = _names[0] if len(_names) == 1 else _names
        # Canonical form keeps the side at the end (border-width-t), matching
        # text-shadow-x. The older border-t-width form stays as an alias.
        BORDER_PROP_UTILITIES[f"border-{_part}-{_side}"] = _spec
        BORDER_PROP_UTILITIES[f"border-{_side}-{_part}"] = _spec

# --- shadow component utilities -------------------------------------------
# CSS has no box-shadow/text-shadow longhands, so each utility sets one
# custom property and re-emits the same composed declaration. Because the
# composed declaration is identical in every rule, class order does not
# matter.
SHADOW_UTILITIES = {
    "shadow-x": (
        "shadow-part",
        "--qd-shadow-x",
        "box-shadow:var(--qd-shadow-x,0) var(--qd-shadow-y,4px) "
        "var(--qd-shadow-blur,8px) var(--qd-shadow-spread,0) "
        "var(--qd-shadow-color,rgba(0,0,0,0.15));",
    ),
    "shadow-y": (
        "shadow-part",
        "--qd-shadow-y",
        "box-shadow:var(--qd-shadow-x,0) var(--qd-shadow-y,4px) "
        "var(--qd-shadow-blur,8px) var(--qd-shadow-spread,0) "
        "var(--qd-shadow-color,rgba(0,0,0,0.15));",
    ),
    "shadow-blur": (
        "shadow-part",
        "--qd-shadow-blur",
        "box-shadow:var(--qd-shadow-x,0) var(--qd-shadow-y,4px) "
        "var(--qd-shadow-blur,8px) var(--qd-shadow-spread,0) "
        "var(--qd-shadow-color,rgba(0,0,0,0.15));",
    ),
    "shadow-spread": (
        "shadow-part",
        "--qd-shadow-spread",
        "box-shadow:var(--qd-shadow-x,0) var(--qd-shadow-y,4px) "
        "var(--qd-shadow-blur,8px) var(--qd-shadow-spread,0) "
        "var(--qd-shadow-color,rgba(0,0,0,0.15));",
    ),
    "shadow-color": (
        "shadow-part",
        "--qd-shadow-color",
        "box-shadow:var(--qd-shadow-x,0) var(--qd-shadow-y,4px) "
        "var(--qd-shadow-blur,8px) var(--qd-shadow-spread,0) "
        "var(--qd-shadow-color,rgba(0,0,0,0.15));",
    ),
    "text-shadow-x": (
        "shadow-part",
        "--qd-text-shadow-x",
        "text-shadow:var(--qd-text-shadow-x,0) "
        "var(--qd-text-shadow-y,1px) var(--qd-text-shadow-blur,2px) "
        "var(--qd-text-shadow-color,rgba(0,0,0,0.35));",
    ),
    "text-shadow-y": (
        "shadow-part",
        "--qd-text-shadow-y",
        "text-shadow:var(--qd-text-shadow-x,0) "
        "var(--qd-text-shadow-y,1px) var(--qd-text-shadow-blur,2px) "
        "var(--qd-text-shadow-color,rgba(0,0,0,0.35));",
    ),
    "text-shadow-blur": (
        "shadow-part",
        "--qd-text-shadow-blur",
        "text-shadow:var(--qd-text-shadow-x,0) "
        "var(--qd-text-shadow-y,1px) var(--qd-text-shadow-blur,2px) "
        "var(--qd-text-shadow-color,rgba(0,0,0,0.35));",
    ),
    "text-shadow-color": (
        "shadow-part",
        "--qd-text-shadow-color",
        "text-shadow:var(--qd-text-shadow-x,0) "
        "var(--qd-text-shadow-y,1px) var(--qd-text-shadow-blur,2px) "
        "var(--qd-text-shadow-color,rgba(0,0,0,0.35));",
    ),
    "ring-width": (
        "shadow-part",
        "--qd-ring-width",
        "box-shadow:0 0 0 var(--qd-ring-width,2px) "
        "var(--qd-ring-color,currentColor);",
    ),
    "ring-color": (
        "shadow-part",
        "--qd-ring-color",
        "box-shadow:0 0 0 var(--qd-ring-width,2px) "
        "var(--qd-ring-color,currentColor);",
    ),
}

# --- flex item / container properties --------------------------------------
FLEX_UTILITIES = {
    "flex-short": ("flex-short",),
    "flex-grow": ("size", "flex-grow"),
    "flex-shrink": ("size", "flex-shrink"),
    "flex-basis": ("size", "flex-basis"),
    "flex-order": ("size", "order"),
    "flex-self": ("align", "align-self"),
    "flex-content": ("content",),
    "flex-justify": ("justify",),
    "flex-items": ("align", "align-items"),
    "flex-dir": ("flex-dir",),
    "flex-wrap": ("flex-wrap",),
    "flex-flow": ("flex-flow",),
    "flex-gap": ("size", "gap"),
    "flex-gap-x": ("size", "column-gap"),
    "flex-gap-y": ("size", "row-gap"),
}

# --- grid ------------------------------------------------------------------
GRID_UTILITIES = {
    "grid": ("grid",),
    "col": ("column",),
    "grid-cols": ("grid-template", "grid-template-columns"),
    "grid-rows": ("grid-template", "grid-template-rows"),
    "grid-flow": ("grid-flow",),
    "grid-auto-cols": ("size", "grid-auto-columns"),
    "grid-auto-rows": ("size", "grid-auto-rows"),
    "grid-gap": ("size", "gap"),
    "grid-gap-x": ("size", "column-gap"),
    "grid-gap-y": ("size", "row-gap"),
    "grid-justify": ("grid-justify",),
    "grid-content": ("grid-content",),
    "grid-items": ("grid-align", "align-items"),
    "grid-self": ("grid-align", "align-self"),
    "grid-justify-items": ("grid-align", "justify-items"),
    "grid-justify-self": ("grid-align", "justify-self"),
    "grid-col": ("grid-line", "grid-column"),
    "grid-row": ("grid-line", "grid-row"),
    "grid-area": ("size", "grid-area"),
}

# --- display ---------------------------------------------------------------
DISPLAY_UTILITIES = {
    "d": "display",
}

# --- typography ------------------------------------------------------------
TYPOGRAPHY_UTILITIES = {
    "text": ("text-short",),
    "text-font": ("size", "font-family"),
    "text-size": ("size", "font-size"),
    "text-weight": ("size", "font-weight"),
    "text-style": ("size", "font-style"),
    "text-variant": ("size", "font-variant"),
    "text-stretch": ("size", "font-stretch"),
    "text-leading": ("size", "line-height"),
    "text-tracking": ("size", "letter-spacing"),
    "text-word-spacing": ("size", "word-spacing"),
    "text-align": ("text-align",),
    "text-align-x": ("size", "text-align"),
    "text-align-y": ("valign",),
    "text-align-last": ("size", "text-align-last"),
    "text-valign": ("valign",),
    "text-indent": ("size", "text-indent"),
    "text-transform": ("size", "text-transform"),
    "text-decoration": ("text-decoration",),
    "text-decoration-line": ("size", "text-decoration-line"),
    "text-decoration-style": ("size", "text-decoration-style"),
    "text-decoration-color": ("color", "text-decoration-color"),
    "text-decoration-thickness": ("size", "text-decoration-thickness"),
    "text-underline": ("text-underline",),
    "text-underline-position": ("size", "text-underline-position"),
    "text-underline-color": ("color", "text-decoration-color"),
    "text-underline-offset": ("size", "text-underline-offset"),
    "text-overflow": ("size", "text-overflow"),
    "text-white-space": ("size", "white-space"),
    "text-break": ("size", "word-break"),
    "text-wrap": ("size", "text-wrap"),
    "text-overflow-wrap": ("size", "overflow-wrap"),
    "text-hyphens": ("size", "hyphens"),
    "text-dir": ("size", "direction"),
    "text-bidi": ("size", "unicode-bidi"),
    "text-writing": ("size", "writing-mode"),
    "text-color": ("color", "color"),
    "text-shadow": ("text-shadow",),
    "text-rendering": ("size", "text-rendering"),
    "text-feature": ("size", "font-feature-settings"),
    "text-tab": ("size", "tab-size"),
    "text-truncate": ("truncate",),
    "text-clamp": ("clamp",),
    "text-selection": ("selection",),
    "text-numeric": ("size", "font-variant-numeric"),
    "text-column": ("columns",),
    "text-column-count": ("size", "column-count"),
    "text-column-width": ("size", "column-width"),
    "text-orient": ("size", "text-orientation"),
    "placeholder": ("placeholder",),
}

# --- gradients -------------------------------------------------------------
GRADIENT_UTILITIES = {
    "bg-gradient": ("gradient", "background-image"),
    "text-gradient": ("text-gradient",),
    "border-gradient": ("border-gradient",),
}

# --- interaction -----------------------------------------------------------
INTERACTION_UTILITIES = {
    "text-select": ("size", "user-select"),
    "cursor": ("size", "cursor"),
    "opacity": ("size", "opacity"),
}

# --- transforms ------------------------------------------------------------
TRANSFORM_UTILITIES = {
    "rotate": ("rotate",),
    "rotate-x": ("rotate-axis", "x"),
    "rotate-y": ("rotate-axis", "y"),
    "rotate-z": ("rotate-axis", "z"),
    "scale": ("scale",),
    "translate": ("translate",),
    "skew": ("skew",),
    "origin": ("size", "transform-origin"),
    "perspective": ("size", "perspective"),
}

# --- lists -----------------------------------------------------------------
LIST_UTILITIES = {
    "list": ("list",),
    "list-type": ("size", "list-style-type"),
    "list-img": ("list-img",),
    "list-position": ("size", "list-style-position"),
}

# --- background images -----------------------------------------------------
BACKGROUND_IMAGE_UTILITIES = {
    "bg-img": ("bg-img-url",),
    "bg-img-url": ("bg-img-url",),
    "bg-img-size": ("size", "background-size"),
    "bg-img-pos": ("size", "background-position"),
    "bg-img-repeat": ("size", "background-repeat"),
    "bg-img-attach": ("size", "background-attachment"),
    "bg-img-clip": ("size", "background-clip"),
    "bg-origin": ("size", "background-origin"),
    "bg-img-origin": ("size", "background-origin"),
}

# --- filters ---------------------------------------------------------------
FILTER_UTILITIES = {
    "filter": ("filter",),
    "backdrop-filter": ("backdrop-filter",),
}

# --- components ------------------------------------------------------------
COMPONENT_UTILITIES = {
    "btn": ("btn", "md"),
    "btn-sm": ("btn", "sm"),
    "btn-lg": ("btn", "lg"),
    "btn-xl": ("btn", "xl"),
    "btn-glass": ("btn-glass", "md"),
    "btn-glass-sm": ("btn-glass", "sm"),
    "btn-glass-lg": ("btn-glass", "lg"),
    "btn-glass-xl": ("btn-glass", "xl"),
}

# --- form controls ---------------------------------------------------------
FORM_UTILITIES = {}
for _size in ("sm", "md", "lg", "xl"):
    _suffix = "" if _size == "md" else f"-{_size}"
    for _kind in (
        "input-text",
        "input-area",
        "input-select",
        "input-check",
        "input-radio",
        "input-switch",
        "input-range",
        "input-file",
        "input-color",
    ):
        FORM_UTILITIES[f"{_kind}{_suffix}"] = (_kind, _size)

# --- layout & box ----------------------------------------------------------
LAYOUT_UTILITIES = {
    "pos": ("size", "position"),
    "z": ("size", "z-index"),
    "overflow": ("size", "overflow"),
    "overflow-x": ("size", "overflow-x"),
    "overflow-y": ("size", "overflow-y"),
    "inset": ("inset",),
    "inset-x": ("inset-axis", "x"),
    "inset-y": ("inset-axis", "y"),
    "visible": ("size", "visibility"),
    "aspect": ("size", "aspect-ratio"),
    "float": ("size", "float"),
    "clear": ("size", "clear"),
    "clip": ("clip",),
    "blend": ("size", "mix-blend-mode"),
    "isolate": ("isolate",),
    "object": ("object",),
    "object-fit": ("size", "object-fit"),
    "object-pos": ("size", "object-position"),
    "column-width": ("size", "column-width"),
    "column-count": ("size", "column-count"),
    "radius-tl": ("size", "border-top-left-radius"),
    "radius-tr": ("size", "border-top-right-radius"),
    "radius-br": ("size", "border-bottom-right-radius"),
    "radius-bl": ("size", "border-bottom-left-radius"),
    "divide": ("divide", "top"),
    "divide-x": ("divide", "left"),
    "divide-y": ("divide", "top"),
    "ring": ("ring",),
    "space-x": ("space", "left"),
    "space-y": ("space", "top"),
    "reader": ("reader",),
}

# --- tables ----------------------------------------------------------------
TABLE_UTILITIES = {
    "table-layout": ("size", "table-layout"),
    "border-collapse": ("size", "border-collapse"),
    "border-spacing": ("border-spacing",),
    "caption-side": ("size", "caption-side"),
    "empty-cells": ("size", "empty-cells"),
    "table": ("table",),
    "table-strip": ("table-strip",),
    "table-hover": ("table-hover",),
    "table-border": ("table-border",),
    "table-size": ("table-size",),
}

# --- inheritance resets ----------------------------------------------------
RESET_UTILITIES = {
    "inherit": ("inherit", "inherit"),
    "no-inherit": ("no-inherit", "initial"),
}

# --- raw pass-through into a fixed property --------------------------------
RAW_UTILITIES = {}


def build_utilities():
    utilities = {}
    for name, prop in COLOR_UTILITIES.items():
        utilities[name] = ("color", prop)
    for name, prop in SIZE_UTILITIES.items():
        utilities[name] = ("size", prop)
    for name, props in MULTI_UTILITIES.items():
        utilities[name] = ("multi", props)
    for name, prefix in BORDER_UTILITIES.items():
        utilities[name] = ("border", prefix)
    for name, prop in BORDER_PROP_UTILITIES.items():
        utilities[name] = ("border-prop", prop)
    for name, spec in SHADOW_UTILITIES.items():
        utilities[name] = spec
    for name, spec in FLEX_UTILITIES.items():
        utilities[name] = spec
    for name, spec in GRID_UTILITIES.items():
        utilities[name] = spec
    for name, prop in DISPLAY_UTILITIES.items():
        utilities[name] = ("size", prop)
    for name, spec in TYPOGRAPHY_UTILITIES.items():
        utilities[name] = spec
    for name, spec in GRADIENT_UTILITIES.items():
        utilities[name] = spec
    for name, spec in INTERACTION_UTILITIES.items():
        utilities[name] = spec
    for name, spec in TRANSFORM_UTILITIES.items():
        utilities[name] = spec
    for name, spec in LIST_UTILITIES.items():
        utilities[name] = spec
    for name, spec in BACKGROUND_IMAGE_UTILITIES.items():
        utilities[name] = spec
    for name, spec in FILTER_UTILITIES.items():
        utilities[name] = spec
    for name, spec in COMPONENT_UTILITIES.items():
        utilities[name] = spec
    for name, spec in FORM_UTILITIES.items():
        utilities[name] = spec
    for name, spec in LAYOUT_UTILITIES.items():
        utilities[name] = spec
    for name, spec in TABLE_UTILITIES.items():
        utilities[name] = spec
    for name, spec in RESET_UTILITIES.items():
        utilities[name] = spec
    for name, prop in RAW_UTILITIES.items():
        utilities[name] = ("raw", prop)

    utilities["shadow"] = ("shadow",)
    utilities["container"] = ("container",)
    utilities["flex"] = ("flex",)
    return utilities


UTILITIES = build_utilities()
