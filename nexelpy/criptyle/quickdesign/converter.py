"""Turn a single class token into a CSS rule string.

This module has no NexelPy dependency so it can be unit-tested on its own.
"""

import re

from .map import (
    BG_LAYER_DECLS,
    COLORS,
    FLEX,
    backdrop_filter_body,
    bg_img_url_body,
    border_body,
    border_spacing_body,
    border_gradient_body,
    button_body,
    button_glass_body,
    clip_body,
    clamp_body,
    columns_body,
    container_body,
    divide_body,
    flex_align_body,
    flex_content_body,
    flex_dir_body,
    flex_flow_body,
    flex_justify_body,
    flex_short_body,
    flex_wrap_body,
    filter_body,
    gradient_list_value,
    inset_axis_body,
    inset_body,
    input_body,
    isolate_body,
    list_body,
    list_img_body,
    object_body,
    placeholder_body,
    reader_body,
    ring_body,
    rotate_body,
    rotate_axis_body,
    scale_body,
    selection_body,
    shadow_body,
    skew_body,
    space_body,
    table_body,
    table_border_body,
    table_hover_body,
    table_size_body,
    table_strip_body,
    text_align_body,
    text_decoration_body,
    text_gradient_body,
    text_short_body,
    text_shadow_body,
    text_underline_body,
    truncate_body,
    translate_body,
    valign_body,
)
from .maps.grid import (
    column_body,
    grid_align_body,
    grid_content_body,
    grid_flow_body,
    grid_justify_body,
    grid_line_body,
    grid_preset_body,
    grid_template_body,
)
from .maps.utilities import UTILITIES
from .reset import inherit_body
from .theme import THEME_TOKENS, resolve_color

# Variants that become a pseudo-class appended to the selector.
PSEUDO_VARIANTS = {
    "hover",
    "focus",
    "active",
    "visited",
    "disabled",
    "checked",
    "focus-visible",
    "focus-within",
    "first",
    "last",
}

# Min-width breakpoints (px).
MEDIA_MIN = {
    "sm": 640,
    "md": 768,
    "lg": 1024,
    "ws": 1280,
    "ul": 1536,
    "uw": 1920,
    # Legacy aliases kept so older classes keep working.
    "xl": 1280,
    "2k": 1920,
    "4k": 2560,
}

# Variants that append a pseudo-element.
PSEUDO_ELEMENTS = {"before", "after", "placeholder"}

# Utilities that accept a leading ``-`` (negative) form.
NEGATABLE_UTILITIES = {
    "m", "mt", "mr", "mb", "ml", "mx", "my",
    "top", "right", "bottom", "left", "inset", "inset-x", "inset-y",
    "translate", "rotate", "rotate-x", "rotate-y", "rotate-z",
    "skew", "scale", "z", "order", "flex-order",
    "text-tracking", "text-word-spacing", "space-x", "space-y",
}

# Kinds that provide a base skin/preset. Their rules are emitted before plain
# utilities so that utilities always win over component defaults (the same
# layering idea Tailwind uses). This keeps overrides independent of where a
# class was first seen across the project.
BASE_COMPONENT_KINDS = {
    "table",
    "table-strip",
    "table-hover",
    "table-border",
    "table-size",
    "btn",
    "btn-glass",
    "container",
    "flex",
    "grid",
}

DIGIT_MAP = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def normalize_digits(value: str) -> str:
    """Convert Persian/Arabic-Indic digits to ASCII in values."""
    return value.translate(DIGIT_MAP)


def normalize_calc(value: str) -> str:
    """Allow ``_`` as a space inside calc/min/max/clamp values."""
    if value.startswith(("calc(", "min(", "max(", "clamp(")):
        return value.replace("_", " ")
    return value


def has_unresolved_variable(value: str) -> bool:
    """True when a ``|`` part is an undefined ``@name`` variable.

    ``@surface`` is accepted as an alias for the theme token ``surface``.
    Unknown variables are skipped instead of leaking ``@name`` into the CSS.
    """
    for part in value.split("|"):
        part = part.strip()
        if part.startswith("@") and part[1:] not in THEME_TOKENS:
            return True
    return False


SIZE_KEYWORDS = {
    "fit": "fit-content",
    "full": "100%",
    "min": "min-content",
    "max": "max-content",
}

SIZE_PROPS = {
    "width",
    "height",
    "max-width",
    "max-height",
    "min-width",
    "min-height",
    "flex-basis",
}


def size_value(prop: str, value: str) -> str:
    """Resolve size keywords such as ``w=fit`` / ``h=full`` / ``w=screen``."""
    if prop not in SIZE_PROPS:
        return value
    if value == "screen":
        return "100vh" if "height" in prop else "100vw"
    return SIZE_KEYWORDS.get(value, value)


def negate_value(value: str) -> str:
    parts = []
    for part in value.split("|"):
        part = part.strip()
        if not part:
            continue
        if part.startswith("-") or part in ("0", "auto", "none"):
            parts.append(part)
        else:
            parts.append("-" + part)
    return "|".join(parts)


def _important(declaration: str) -> str:
    items = [item.strip() for item in declaration.split(";") if item.strip()]
    return ";".join(item + " !important" for item in items) + ";"


def _apply_important(body):
    if isinstance(body, tuple) and body[0] == "component":
        return ("component", [
            (suffix, _important(declaration))
            for suffix, declaration in body[1]
        ])
    if isinstance(body, tuple) and body[0] == "border-gradient":
        return (
            "border-gradient",
            _important(body[1]),
            _important(body[2]),
            _important(body[3]),
        )
    return _important(body)


def _inject_content(body):
    if isinstance(body, tuple) and body[0] == "component":
        items = list(body[1])
        if items and "content:" not in items[0][1]:
            items[0] = (items[0][0], 'content:"";' + items[0][1])
        return ("component", items)
    if isinstance(body, tuple) and body[0] == "border-gradient":
        if "content:" not in body[1]:
            return (
                "border-gradient",
                'content:"";' + body[1],
                body[2],
                body[3],
            )
        return body
    if "content:" not in body:
        return 'content:"";' + body
    return body


def css_escape(value: str) -> str:
    """Escape a class name for use in a CSS selector (CSS.escape polyfill)."""
    if not value:
        return ""
    result = []
    for index, char in enumerate(value):
        code = ord(char)
        if code == 0:
            result.append("\ufffd")
        elif (
            (1 <= code <= 0x1F)
            or code == 0x7F
            or (index == 0 and char.isdigit())
            or (index == 1 and char.isdigit() and value[0] == "-")
        ):
            result.append("\\%x " % code)
        elif index == 0 and char == "-" and len(value) == 1:
            result.append("\\-")
        elif code >= 0x80 or char in "-_" or char.isalnum():
            result.append(char)
        else:
            result.append("\\" + char)
    return "".join(result)


def resolve_body(utility: str, value: str):
    """Return the declaration body (``a:b;c:d;``) for a utility, or None."""
    spec = UTILITIES.get(utility)
    if spec is None:
        return None
    kind = spec[0]
    if kind == "color":
        if utility == "bg" and value == "none":
            return "background-color:transparent;"
        return f"{spec[1]}:{resolve_color(value)};"
    if kind == "size":
        if spec[1] == "font-family" and ";" in value:
            families = [part.strip() for part in value.split(";") if part.strip()]
            return f"font-family:{', '.join(families)};"
        if "|" in value:
            value = value.replace("|", " ")
        return f"{spec[1]}:{size_value(spec[1], value)};"
    if kind == "raw":
        return f"{spec[1]}:{value.replace('-', ' ')};"
    if kind == "shadow":
        return shadow_body(value)
    if kind == "multi":
        return "".join(f"{prop}:{value};" for prop in spec[1])
    if kind == "border":
        return border_body(value, spec[1])
    if kind == "border-prop":
        props = spec[1] if isinstance(spec[1], tuple) else (spec[1],)
        decls = []
        for prop in props:
            if prop.endswith("-color"):
                decls.append(f"{prop}:{resolve_color(value)};")
            else:
                decls.append(f"{prop}:{value};")
        return "".join(decls)
    if kind == "shadow-part":
        var, composed = spec[1], spec[2]
        if var.endswith("-color"):
            value = resolve_color(value)
        return f"{var}:{value};{composed}"
    if kind == "flex-dir":
        return flex_dir_body(value)
    if kind == "flex-wrap":
        return flex_wrap_body(value)
    if kind == "flex-flow":
        return flex_flow_body(value)
    if kind == "flex-short":
        return flex_short_body(value)
    if kind == "justify":
        return flex_justify_body(value)
    if kind == "content":
        return flex_content_body(value)
    if kind == "align":
        return flex_align_body(spec[1], value)
    if kind == "text-shadow":
        return text_shadow_body(value)
    if kind == "text-align":
        return text_align_body(value)
    if kind == "valign":
        return valign_body(value)
    if kind == "text-decoration":
        return text_decoration_body(value)
    if kind == "text-underline":
        return text_underline_body(value)
    if kind == "text-short":
        return text_short_body(value)
    if kind == "truncate":
        return truncate_body(value)
    if kind == "clamp":
        return clamp_body(value)
    if kind == "selection":
        return selection_body(value)
    if kind == "columns":
        return columns_body(value)
    if kind == "placeholder":
        return placeholder_body(value)
    if kind == "gradient":
        gradient = gradient_list_value(value)
        if gradient is None:
            return None
        if utility == "bg-gradient":
            if ";" in value:
                count = len([p for p in value.split(";") if p.strip()])
                clips = ", ".join(
                    ["border-area", "border-box"] + ["border-box"] * count
                )
                images = (
                    f"var(--qd-border, none), var(--qd-image, none), {gradient}"
                )
                return (
                    f"--qd-gradient:{gradient};"
                    f"background-image:{images};"
                    f"-webkit-background-clip:{clips};"
                    f"background-clip:{clips};"
                )
            return f"--qd-gradient:{gradient};" + BG_LAYER_DECLS
        return f"{spec[1]}:{gradient};"
    if kind == "text-gradient":
        return text_gradient_body(value)
    if kind == "border-gradient":
        return border_gradient_body(value)
    if kind == "rotate":
        return rotate_body(value)
    if kind == "rotate-axis":
        return rotate_axis_body(spec[1], value)
    if kind == "scale":
        return scale_body(value)
    if kind == "translate":
        return translate_body(value)
    if kind == "skew":
        return skew_body(value)
    if kind == "list":
        return list_body(value)
    if kind == "list-img":
        return list_img_body(value)
    if kind == "bg-img-url":
        return bg_img_url_body(value)
    if kind == "filter":
        return filter_body(value)
    if kind == "backdrop-filter":
        return backdrop_filter_body(value)
    if kind == "btn":
        return button_body(value, spec[1])
    if kind == "btn-glass":
        return button_glass_body(value, spec[1])
    if kind.startswith("input-"):
        return input_body(kind, value, spec[1])
    if kind == "inset":
        return inset_body(value)
    if kind == "inset-axis":
        return inset_axis_body(spec[1], value)
    if kind == "isolate":
        return isolate_body(value)
    if kind == "object":
        return object_body(value)
    if kind == "clip":
        return clip_body(value)
    if kind == "divide":
        return divide_body(spec[1], value)
    if kind == "ring":
        return ring_body(value)
    if kind == "border-spacing":
        return border_spacing_body(value)
    if kind == "space":
        return space_body(spec[1], value)
    if kind == "table":
        return table_body(value)
    if kind == "table-strip":
        return table_strip_body(value)
    if kind == "table-hover":
        return table_hover_body(value)
    if kind == "table-border":
        return table_border_body(value)
    if kind == "table-size":
        return table_size_body(value)
    if kind in ("inherit", "no-inherit"):
        return inherit_body(value, spec[1])
    if kind == "grid":
        return grid_preset_body(value)
    if kind == "column":
        return column_body(value)
    if kind == "grid-template":
        return grid_template_body(spec[1], value)
    if kind == "grid-flow":
        return grid_flow_body(value)
    if kind == "grid-justify":
        return grid_justify_body(value)
    if kind == "grid-content":
        return grid_content_body(value)
    if kind == "grid-align":
        return grid_align_body(spec[1], value)
    if kind == "grid-line":
        return grid_line_body(spec[1], value)
    if kind == "reader":
        return reader_body(value)
    if kind == "container":
        return container_body(value)
    if kind == "flex":
        return FLEX.get(value)
    return None


def build_rule(
    token: str,
    selector_override: str | None = None,
    selector_token: str | None = None,
):
    """Build one CSS rule for a class token, or None if it cannot be resolved.

    ``selector_override`` replaces the auto-generated ``.<token>`` base
    selector. Macros use it to render every sub-token under one class, e.g.
    ``.@@btn`` / ``.@@btn:hover``. ``selector_token`` lets the selector keep the
    original (unresolved) token while ``token`` carries the substituted value,
    so ``text=@color1`` still matches the literal class name in HTML.
    """
    if "=" not in token:
        return None
    head, value = token.split("=", 1)
    head_parts = head.split(":")
    utility = head_parts[-1].strip()
    variants = head_parts[:-1]
    value = normalize_digits(value.strip())

    important = False
    if utility.endswith("!"):
        important = True
        utility = utility[:-1].strip()
    if value.startswith("!"):
        important = True
        value = value[1:].strip()
    elif value.endswith("!"):
        important = True
        value = value[:-1].strip()

    if not utility or not value:
        return None

    if utility.startswith("-"):
        base_utility = utility[1:]
        if base_utility not in NEGATABLE_UTILITIES:
            return None
        utility = base_utility
        value = negate_value(value)

    value = normalize_calc(value)
    if has_unresolved_variable(value):
        return None
    body = resolve_body(utility, value)
    if not body:
        return None

    selector = selector_override or ("." + css_escape(selector_token or token))
    prefix = ""
    media = None
    theme = None
    needs_content = False
    for variant in variants:
        if variant in PSEUDO_VARIANTS:
            selector += ":" + variant
        elif variant in PSEUDO_ELEMENTS:
            selector += "::" + variant
            if variant in ("before", "after"):
                needs_content = True
        elif variant in MEDIA_MIN:
            media = f"(min-width:{MEDIA_MIN[variant]}px)"
        elif variant.startswith("max-") and variant[4:] in MEDIA_MIN:
            media = f"(max-width:{MEDIA_MIN[variant[4:]]}px)"
        elif variant == "dark":
            theme = "dark"
        elif variant == "light":
            theme = "light"
        elif variant == "print":
            media = "print"
        elif variant == "motion-reduce":
            media = "(prefers-reduced-motion: reduce)"
        elif variant == "group-hover":
            prefix = ".group:hover " + prefix
        elif variant == "peer-checked":
            prefix = ".peer:checked ~ " + prefix
        elif variant == "rtl":
            selector += ":dir(rtl)"
        elif variant == "ltr":
            selector += ":dir(ltr)"
        elif variant.startswith("aria-") and len(variant) > 5:
            selector += f'[aria-{variant[5:]}="true"]'
        elif variant.startswith("data-") and len(variant) > 5:
            selector += f"[{variant}]"
        else:
            return None

    selector = prefix + selector

    if needs_content:
        body = _inject_content(body)
    if important:
        body = _apply_important(body)

    def emit(sel: str) -> str:
        if isinstance(body, tuple) and body[0] == "component":
            return "".join(
                f"{sel}{suffix}{{{declaration}}}"
                for suffix, declaration in body[1]
            )
        if isinstance(body, tuple) and body[0] == "border-gradient":
            base, gradient_decls, fallback = body[1], body[2], body[3]
            return (
                f"{sel}{{{base}}}"
                f"@supports (background-clip: border-area)"
                f"{{{sel}{{{gradient_decls}}}}}"
                f"@supports not (background-clip: border-area)"
                f"{{{sel}::before{{{fallback}}}}}"
            )
        return f"{sel}{{{body}}}"

    if theme is not None:
        # Manual switch only: light is the default, dark is opt-in via
        # ``data-theme="dark"``. The OS preference is ignored.
        manual = emit(f':root[data-theme="{theme}"] ' + selector)
        if media is not None:
            manual = f"@media {media}{{{manual}}}"
        return manual

    rule = emit(selector)
    if media is not None:
        rule = f"@media {media}{{{rule}}}"
    return rule


def split_classes(raw: str):
    """Split a Class attribute value on whitespace.

    Whitespace only, so values may contain ``(``, ``)`` and ``,`` such as
    ``bg=rgb(23,23,23)``.
    """
    return [token for token in raw.split() if token]


def utility_kind(token: str):
    """Return the registry kind for a class token, or None."""
    if "=" not in token:
        return None
    utility = token.split("=", 1)[0].split(":")[-1].strip()
    if utility.endswith("!"):
        utility = utility[:-1].strip()
    if utility.startswith("-"):
        utility = utility[1:]
    spec = UTILITIES.get(utility)
    return spec[0] if spec else None


def is_base_component(token: str) -> bool:
    """True for component/preset classes that should sit in the base layer."""
    kind = utility_kind(token)
    if kind is None:
        return False
    return kind in BASE_COMPONENT_KINDS or kind.startswith("input-")


def generate_css(classes):
    """Return de-duplicated CSS rules in two layers.

    Base components/presets (``table``, ``btn``, ``input-*``, ``container``,
    ``flex``) are emitted first; plain utilities come after. Utilities keep
    their first-seen source order within each layer. This means a utility such
    as ``w=50%`` or ``radius=1rem`` always overrides a component default like
    ``table``'s ``width:100%``, regardless of where either class first appeared
    in the project. Within the utility layer, later classes still override
    earlier ones (e.g. compact border over simple border).
    """
    base_rules = []
    util_rules = []
    seen = set()
    for token in classes:
        rule = build_rule(token)
        if rule is None or rule in seen:
            continue
        seen.add(rule)
        target = base_rules if is_base_component(token) else util_rules
        target.append(rule)
    return base_rules + util_rules
