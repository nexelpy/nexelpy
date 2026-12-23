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
    "t": "color",
    "fill": "fill",
    "stroke": "stroke",
    "svg-fill": "background-color",
    "svg-stroke": "background-color",
    "caret": "caret-color",
    "accent": "accent-color",
}

# --- size receivers --------------------------------------------------------
SIZE_UTILITIES = {
    "w": "width",
    "h": "height",
    "svg-w": "width",
    "svg-h": "height",
    "mw": "max-width",
    "mh": "max-height",
    "max-w": "max-width",
    "max-h": "max-height",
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
    "br": "border-radius",
    "btn-size": "font-size",
    "input-text-size": "font-size",
    "input-area-size": "font-size",
    "input-select-size": "font-size",
    "input-check-size": "font-size",
    "input-radio-size": "font-size",
    "input-switch-size": "font-size",
    "input-range-size": "font-size",
    "input-file-size": "font-size",
    "input-color-size": "font-size",
    "popup-size": "--qd-popup-size",
    "popup-offset": "--qd-popup-offset",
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
    "br-b": ("border-bottom-left-radius", "border-bottom-right-radius"),
    "br-t": ("border-top-left-radius", "border-top-right-radius"),
    "br-r": ("border-top-right-radius", "border-bottom-right-radius"),
    "br-l": ("border-top-left-radius", "border-bottom-left-radius"),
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
        # text-shadow-x.
        BORDER_PROP_UTILITIES[f"border-{_part}-{_side}"] = _spec

# --- shadow component utilities -------------------------------------------
# CSS has no box-shadow/text-shadow longhands, so each utility sets one
# custom property and re-emits the same composed declaration. Because the
# composed declaration is identical in every rule, class order does not
# matter.
SHADOW_UTILITIES = {
    "sh-x": (
        "shadow-part",
        "--qd-sh-x",
        "box-shadow:var(--qd-sh-x,0) var(--qd-sh-y,4px) "
        "var(--qd-sh-blur,8px) var(--qd-sh-spread,0) "
        "var(--qd-sh-color,rgba(0,0,0,0.15));",
    ),
    "sh-y": (
        "shadow-part",
        "--qd-sh-y",
        "box-shadow:var(--qd-sh-x,0) var(--qd-sh-y,4px) "
        "var(--qd-sh-blur,8px) var(--qd-sh-spread,0) "
        "var(--qd-sh-color,rgba(0,0,0,0.15));",
    ),
    "sh-blur": (
        "shadow-part",
        "--qd-sh-blur",
        "box-shadow:var(--qd-sh-x,0) var(--qd-sh-y,4px) "
        "var(--qd-sh-blur,8px) var(--qd-sh-spread,0) "
        "var(--qd-sh-color,rgba(0,0,0,0.15));",
    ),
    "sh-spread": (
        "shadow-part",
        "--qd-sh-spread",
        "box-shadow:var(--qd-sh-x,0) var(--qd-sh-y,4px) "
        "var(--qd-sh-blur,8px) var(--qd-sh-spread,0) "
        "var(--qd-sh-color,rgba(0,0,0,0.15));",
    ),
    "sh-color": (
        "shadow-part",
        "--qd-sh-color",
        "box-shadow:var(--qd-sh-x,0) var(--qd-sh-y,4px) "
        "var(--qd-sh-blur,8px) var(--qd-sh-spread,0) "
        "var(--qd-sh-color,rgba(0,0,0,0.15));",
    ),
    "t-shadow-x": (
        "shadow-part",
        "--qd-t-shadow-x",
        "text-shadow:var(--qd-t-shadow-x,0) "
        "var(--qd-t-shadow-y,1px) var(--qd-t-shadow-blur,2px) "
        "var(--qd-t-shadow-color,rgba(0,0,0,0.35));",
    ),
    "t-shadow-y": (
        "shadow-part",
        "--qd-t-shadow-y",
        "text-shadow:var(--qd-t-shadow-x,0) "
        "var(--qd-t-shadow-y,1px) var(--qd-t-shadow-blur,2px) "
        "var(--qd-t-shadow-color,rgba(0,0,0,0.35));",
    ),
    "t-shadow-blur": (
        "shadow-part",
        "--qd-t-shadow-blur",
        "text-shadow:var(--qd-t-shadow-x,0) "
        "var(--qd-t-shadow-y,1px) var(--qd-t-shadow-blur,2px) "
        "var(--qd-t-shadow-color,rgba(0,0,0,0.35));",
    ),
    "t-shadow-color": (
        "shadow-part",
        "--qd-t-shadow-color",
        "text-shadow:var(--qd-t-shadow-x,0) "
        "var(--qd-t-shadow-y,1px) var(--qd-t-shadow-blur,2px) "
        "var(--qd-t-shadow-color,rgba(0,0,0,0.35));",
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
    "t": ("text-short",),
    "t-font": ("size", "font-family"),
    "t-size": ("size", "font-size"),
    "t-weight": ("size", "font-weight"),
    "t-style": ("size", "font-style"),
    "t-variant": ("size", "font-variant"),
    "t-stretch": ("size", "font-stretch"),
    "t-leading": ("size", "line-height"),
    "t-tracking": ("size", "letter-spacing"),
    "t-word-spacing": ("size", "word-spacing"),
    "t-align": ("text-align",),
    "t-align-x": ("size", "text-align"),
    "t-align-y": ("valign",),
    "t-align-last": ("size", "text-align-last"),
    "t-valign": ("valign",),
    "t-indent": ("size", "text-indent"),
    "t-transform": ("size", "text-transform"),
    "t-decoration": ("text-decoration",),
    "t-decoration-line": ("size", "text-decoration-line"),
    "t-decoration-style": ("size", "text-decoration-style"),
    "t-decoration-color": ("color", "text-decoration-color"),
    "t-decoration-thickness": ("size", "text-decoration-thickness"),
    "t-underline": ("text-underline",),
    "t-underline-position": ("size", "text-underline-position"),
    "t-underline-color": ("color", "text-decoration-color"),
    "t-underline-offset": ("size", "text-underline-offset"),
    "t-overflow": ("size", "text-overflow"),
    "t-white-space": ("size", "white-space"),
    "t-break": ("size", "word-break"),
    "t-wrap": ("size", "text-wrap"),
    "t-overflow-wrap": ("size", "overflow-wrap"),
    "t-hyphens": ("size", "hyphens"),
    "t-dir": ("size", "direction"),
    "t-bidi": ("size", "unicode-bidi"),
    "t-writing": ("size", "writing-mode"),
    "t-color": ("color", "color"),
    "t-shadow": ("text-shadow",),
    "t-rendering": ("size", "text-rendering"),
    "t-feature": ("size", "font-feature-settings"),
    "t-tab": ("size", "tab-size"),
    "t-truncate": ("truncate",),
    "t-clamp": ("clamp",),
    "t-selection": ("selection",),
    "t-numeric": ("size", "font-variant-numeric"),
    "t-column": ("columns",),
    "t-column-count": ("size", "column-count"),
    "t-column-width": ("size", "column-width"),
    "t-orient": ("size", "text-orientation"),
    "placeholder": ("placeholder",),
}

# --- gradients -------------------------------------------------------------
GRADIENT_UTILITIES = {
    "bg-gradient": ("gradient", "background-image"),
    "t-gradient": ("text-gradient",),
    "border-gradient": ("border-gradient",),
}

# --- interaction -----------------------------------------------------------
INTERACTION_UTILITIES = {
    "t-select": ("size", "user-select"),
    "cursor": ("size", "cursor"),
    "opacity": ("size", "opacity"),
    "pointer": ("size", "pointer-events"),
    "zoom": ("size", "zoom"),
    "transition": ("transition",),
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
    "btn": ("btn",),
    "btn-glass": ("btn-glass", 0),
    "btn-neu": ("btn-neu", "raised"),
    "btn-neu-inset": ("btn-neu", "inset"),
    "neu": ("neu", "raised"),
    "neu-inset": ("neu", "inset"),
    "glass": ("glass",),
    "circle": ("circle",),
    "popup": ("popup",),
}
for _level in range(1, 11):
    COMPONENT_UTILITIES[f"btn-glass-{_level}"] = ("btn-glass", _level)

# --- form controls ---------------------------------------------------------
_INPUT_KINDS = (
    "input-text",
    "input-area",
    "input-select",
    "input-check",
    "input-radio",
    "input-switch",
    "input-range",
    "input-file",
    "input-color",
)
FORM_UTILITIES = {}
for _kind in _INPUT_KINDS:
    FORM_UTILITIES[_kind] = (_kind, "md")
    FORM_UTILITIES[f"{_kind}-glass"] = (f"{_kind}-glass", 0)
    for _level in range(1, 11):
        FORM_UTILITIES[f"{_kind}-glass-{_level}"] = (
            f"{_kind}-glass",
            _level,
        )
    FORM_UTILITIES[f"{_kind}-neu"] = (f"{_kind}-neu", "raised")
    FORM_UTILITIES[f"{_kind}-neu-inset"] = (f"{_kind}-neu", "inset")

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
    "br-tl": ("size", "border-top-left-radius"),
    "br-tr": ("size", "border-top-right-radius"),
    "br-br": ("size", "border-bottom-right-radius"),
    "br-bl": ("size", "border-bottom-left-radius"),
    "divide": ("divide", "top"),
    "divide-x": ("divide", "left"),
    "divide-y": ("divide", "top"),
    "hr": ("rule", "h"),
    "vr": ("rule", "v"),
    "hr-gradient": ("rule-gradient", "h"),
    "vr-gradient": ("rule-gradient", "v"),
    "hr-shadow": ("shadow",),
    "vr-shadow": ("shadow",),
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

    utilities["sh"] = ("shadow",)
    utilities["container"] = ("container",)
    utilities["flex"] = ("flex",)
    utilities["font-face"] = ("font-face",)
    utilities["mask"] = ("mask",)
    utilities["svg-url"] = ("svg-url",)
    utilities["svg-color"] = ("svg-color",)
    utilities["svg-size"] = ("svg-size",)
    utilities["response-scale"] = ("response-scale",)
    utilities["no-rs"] = ("no-rs",)
    return utilities


UTILITIES = build_utilities()
