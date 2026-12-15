"""QuickDesign map: which utility maps to which CSS declaration(s).

Value model
-----------
* Colors: a value that is a palette key (``red-5``) is looked up in ``COLORS``;
  any other value is written straight into the CSS value
  (``bg=#fff`` -> ``background-color: #fff``, ``bg=rgb(23,23,23)``).
* Sizes: no lookup at all. Whatever the user writes after ``=`` is placed
  directly in the CSS value (``w=123px`` -> ``width: 123px``).

Utility kinds
------------
* "color"      value -> color property
* "size"       value -> size property (raw)
* "raw"        value -> arbitrary property (raw, dash -> space)
* "multi"      raw value copied into several properties (``mx``, ``py``, ...)
* "border"     color / width / compact ``width|style|color`` for border/outline
* "shadow"     color-only -> colored default shadow; length-only -> Y-offset
               shadow; ``|`` list -> compact box-shadow (palette colors ok)
"""

import re
from urllib.parse import quote

from .maps.colors import COLORS
from .maps.layout import CONTAINERS, CONTAINER_FULL, FLEX
from .maps.utilities import UTILITIES
from .theme import THEME_TOKENS, resolve_color

COLOR_FUNCTIONS = (
    "rgb(",
    "rgba(",
    "hsl(",
    "hsla(",
    "hwb(",
    "lab(",
    "lch(",
    "oklab(",
    "oklch(",
    "color(",
)


def is_color(value: str) -> bool:
    if value.startswith("@") and value[1:] in THEME_TOKENS:
        return True
    if value in THEME_TOKENS:
        return True
    if value in COLORS:
        return True
    if value.startswith("#"):
        return True
    return value.startswith(COLOR_FUNCTIONS)


LENGTH_RE = re.compile(
    r"^-?\d+(\.\d+)?(px|pt|pc|rem|em|%|vh|vw|vmin|vmax|ch|ex|cm|mm|in)?$"
)

FONT_WEIGHT_KEYWORDS = {
    "thin", "extralight", "light", "normal", "medium",
    "semibold", "bold", "extrabold", "black", "bolder", "lighter",
}

FONT_STYLE_KEYWORDS = {"italic", "oblique"}

SHADOW_DEFAULT_OFFSETS = "0 4px"
SHADOW_DEFAULT_BLUR = "8px"
SHADOW_DEFAULT_COLOR = "rgba(0,0,0,0.15)"

# Separator for comma-list properties (box-shadow, text-shadow, ...). ``|`` is
# already the intra-shadow field separator and ``,`` collides with rgb()/rgba()
# and url() values, so ``;`` joins several shadow layers into one declaration.
MULTI_SEP = ";"


def _split_multi(value: str):
    """Split a value into comma-list layers (``a;b`` -> ``["a", "b"]``)."""
    return [part.strip() for part in value.split(MULTI_SEP) if part.strip()]


def is_length(value: str) -> bool:
    return bool(LENGTH_RE.match(value))


def _length_px(value: str) -> str:
    """Give a bare number a ``px`` unit (``-4`` -> ``-4px``); keep ``0``."""
    if re.fullmatch(r"-?\d+(\.\d+)?", value) and float(value) != 0:
        return value + "px"
    return value


def shadow_body(value: str) -> str:
    """Build a box-shadow from a color, a length, or a compact list.

    * A color -> colored default shadow.
    * A single length -> that value is the **Y offset** (``0 <value> 8px``).
    * A ``|``-separated list -> ``x|y|blur|spread|color``; the color may be a
      palette key such as ``orange-13``.
    * Several ``;``-separated layers -> a comma-separated multi-shadow.
    """
    return _shadow_body(value, "box-shadow")


def text_shadow_body(value: str) -> str:
    return _shadow_body(value, "text-shadow")


def _shadow_value(value: str):
    """Render one shadow layer (without the ``prop:`` prefix)."""
    value = value.strip()
    if value == "none":
        return "none"
    if "|" in value:
        return _shadow_compact_value(value)
    if is_color(value):
        return (
            f"{SHADOW_DEFAULT_OFFSETS} {SHADOW_DEFAULT_BLUR} "
            f"{resolve_color(value)}"
        )
    if is_length(value):
        return (
            f"0 {_length_px(value)} {SHADOW_DEFAULT_BLUR} "
            f"{SHADOW_DEFAULT_COLOR}"
        )
    return value.replace("-", " ")


def _shadow_body(value: str, prop: str):
    """Build a (possibly multi-layer) box-shadow/text-shadow declaration.

    Layers are joined with ``;`` -> ``box-shadow: layer1, layer2`` so a
    neomorphism-style double shadow fits in a single class::

        shadow=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff
    """
    layers = _split_multi(value)
    if not layers:
        return None
    values = []
    for layer in layers:
        rendered = _shadow_value(layer)
        if rendered is None:
            return None
        values.append(rendered)
    return f"{prop}:{', '.join(values)};"


def _shadow_compact_value(value: str):
    """Parse ``x|y|blur|spread|color`` (any tail may be omitted)."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    color = None
    last = parts[-1]
    if is_color(last):
        color = resolve_color(last)
        parts.pop()
    body = " ".join(_length_px(part) for part in parts)
    if color:
        body = f"{body} {color}".strip()
    if not body:
        return None
    return body


BORDER_STYLES = {
    "none",
    "hidden",
    "dotted",
    "dashed",
    "solid",
    "double",
    "groove",
    "ridge",
    "inset",
    "outset",
}


def _border_prefixes(prefix: str):
    if prefix == "border-x":
        return ("border-left", "border-right")
    if prefix == "border-y":
        return ("border-top", "border-bottom")
    return (prefix,)


def border_body(value: str, prefix: str) -> str:
    """Build border/outline declarations.

    * color          -> color + ``solid`` style (so it is actually visible)
    * style keyword  -> style only
    * width          -> width + ``solid`` style
    * ``width|style|color`` -> each part in any order
    """
    prefixes = _border_prefixes(prefix)
    value = value.strip()
    if "|" in value:
        widths = []
        style = color = None
        for part in (p.strip() for p in value.split("|") if p.strip()):
            if is_color(part):
                color = resolve_color(part)
            elif part in BORDER_STYLES:
                style = part
            else:
                widths.append(part)
        width = widths[0] if widths else None
        offset = widths[1] if len(widths) > 1 else None
        decls = []
        for side in prefixes:
            if width:
                decls.append(f"{side}-width:{width}")
            if style:
                decls.append(f"{side}-style:{style}")
            if color:
                decls.append(f"{side}-color:{color}")
            if side == "outline" and offset:
                decls.append(f"outline-offset:{offset}")
        return ";".join(decls) + ";" if decls else None
    if value in BORDER_STYLES:
        return "".join(f"{side}-style:{value};" for side in prefixes)
    if is_color(value):
        color = resolve_color(value)
        return "".join(
            f"{side}-color:{color};{side}-style:solid;" for side in prefixes
        )
    return "".join(
        f"{side}-width:{value};{side}-style:solid;" for side in prefixes
    )


FLEX_DIR = {
    "row": "row",
    "col": "column",
    "column": "column",
    "row-reverse": "row-reverse",
    "col-reverse": "column-reverse",
    "column-reverse": "column-reverse",
}

FLEX_WRAP = {
    "wrap": "wrap",
    "nowrap": "nowrap",
    "reverse": "wrap-reverse",
    "wrap-reverse": "wrap-reverse",
}

JUSTIFY_VALUES = {
    "start": "flex-start",
    "center": "center",
    "end": "flex-end",
    "between": "space-between",
    "around": "space-around",
    "evenly": "space-evenly",
}

ALIGN_VALUES = {
    "start": "flex-start",
    "center": "center",
    "end": "flex-end",
    "stretch": "stretch",
    "baseline": "baseline",
}

CONTENT_VALUES = {**JUSTIFY_VALUES, "stretch": "stretch"}


def flex_justify_body(value: str) -> str:
    return f"justify-content:{JUSTIFY_VALUES.get(value, value)};"


def flex_content_body(value: str) -> str:
    return f"align-content:{CONTENT_VALUES.get(value, value)};"


def flex_align_body(prop: str, value: str) -> str:
    return f"{prop}:{ALIGN_VALUES.get(value, value)};"


def flex_dir_body(value: str) -> str:
    return f"flex-direction:{FLEX_DIR.get(value, value)};"


def flex_wrap_body(value: str) -> str:
    return f"flex-wrap:{FLEX_WRAP.get(value, value)};"


def flex_flow_body(value: str):
    """``dir|wrap`` (wrap optional), with the same token aliases as above."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    direction = FLEX_DIR.get(parts[0], parts[0])
    if len(parts) > 1:
        wrap = FLEX_WRAP.get(parts[1], parts[1])
        return f"flex-flow:{direction} {wrap};"
    return f"flex-flow:{direction};"


def flex_short_body(value: str) -> str:
    """``grow|shrink|basis`` -> ``flex: grow shrink basis`` (or raw keyword)."""
    value = value.strip()
    if "|" in value:
        parts = [part.strip() for part in value.split("|") if part.strip()]
        return f"flex:{' '.join(parts)};"
    return f"flex:{value};"


# --- typography ------------------------------------------------------------
TEXT_ALIGN_X = {
    "start": "start",
    "end": "end",
    "left": "left",
    "right": "right",
    "center": "center",
}

TEXT_ALIGN_Y = {
    "top": "top",
    "center": "middle",
    "bottom": "bottom",
}

DECORATION_LINES = {"none", "underline", "overline", "line-through", "blink"}
DECORATION_STYLES = {"solid", "double", "dotted", "dashed", "wavy"}
UNDERLINE_POSITIONS = {"auto", "from-font", "under", "left", "right"}


def text_align_body(value: str) -> str:
    """``text-align=x-y`` sets horizontal + vertical (X first, then Y)."""
    value = value.strip()
    if "-" in value:
        x, y = value.split("-", 1)
        if x in TEXT_ALIGN_X and y in TEXT_ALIGN_Y:
            return (
                f"text-align:{TEXT_ALIGN_X[x]};"
                f"vertical-align:{TEXT_ALIGN_Y[y]};"
            )
        return None
    if value in TEXT_ALIGN_X:
        return f"text-align:{TEXT_ALIGN_X[value]};"
    if value in TEXT_ALIGN_Y:
        return f"vertical-align:{TEXT_ALIGN_Y[value]};"
    return f"text-align:{value};"


def valign_body(value: str) -> str:
    return f"vertical-align:{TEXT_ALIGN_Y.get(value, value)};"


def text_decoration_body(value: str):
    """``line|style|color|thickness`` in any order."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    line = style = color = thickness = None
    for part in parts:
        if is_color(part):
            color = resolve_color(part)
        elif part in DECORATION_LINES:
            line = part
        elif part in DECORATION_STYLES:
            style = part
        else:
            thickness = part
    decls = []
    if line:
        decls.append(f"text-decoration-line:{line}")
    if style:
        decls.append(f"text-decoration-style:{style}")
    if color:
        decls.append(f"text-decoration-color:{color}")
    if thickness:
        decls.append(f"text-decoration-thickness:{thickness}")
    return ";".join(decls) + ";" if decls else None


def text_underline_body(value: str):
    """``position|color|offset``; always turns the underline line on."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    position = color = offset = None
    for part in parts:
        if is_color(part):
            color = resolve_color(part)
        elif part in UNDERLINE_POSITIONS:
            position = part
        else:
            offset = part
    decls = ["text-decoration-line:underline"]
    if position:
        decls.append(f"text-underline-position:{position}")
    if color:
        decls.append(f"text-decoration-color:{color}")
    if offset:
        decls.append(f"text-underline-offset:{offset}")
    return ";".join(decls) + ";"


def text_short_body(value: str):
    """``size|color|weight|family`` in any order (``text=`` shorthand)."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    decls = []
    for part in parts:
        if is_color(part):
            decls.append(f"color:{resolve_color(part)}")
        elif re.fullmatch(r"\d+(\.\d+)?", part):
            number = float(part)
            if number.is_integer() and 100 <= number <= 900 and number % 100 == 0:
                decls.append(f"font-weight:{part}")
            else:
                decls.append(f"line-height:{part}")
        elif is_length(part):
            decls.append(f"font-size:{part}")
        elif part in FONT_WEIGHT_KEYWORDS:
            decls.append(f"font-weight:{part}")
        elif part in FONT_STYLE_KEYWORDS:
            decls.append(f"font-style:{part}")
        else:
            decls.append(f"font-family:{part}")
    return ";".join(decls) + ";"


def truncate_body(value: str) -> str:
    return "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;"


def clamp_body(value: str) -> str:
    return (
        "display:-webkit-box;-webkit-box-orient:vertical;"
        f"-webkit-line-clamp:{value.strip()};overflow:hidden;"
    )


def selection_body(value: str):
    color = resolve_color(value.strip())
    text = _contrast_text(color)
    return (
        "component",
        [("::selection", f"background-color:{color};color:{text};")],
    )


def columns_body(value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    return f"columns:{' '.join(parts)};"


def placeholder_body(value: str):
    parts = [part.strip() for part in value.split("|") if part.strip()]
    color = None
    size = None
    for part in parts:
        if is_color(part):
            color = resolve_color(part)
        elif is_length(part):
            size = part
        else:
            color = part
    decls = ["opacity:1"]
    if color:
        decls.append(f"color:{color}")
    if size:
        decls.append(f"font-size:{size}")
    return (
        "component",
        [("::placeholder", ";".join(decls) + ";")],
    )


# --- gradients -------------------------------------------------------------
GRADIENT_TYPES = {
    "linear": "linear-gradient",
    "radial": "radial-gradient",
    "conic": "conic-gradient",
    "repeat-linear": "repeating-linear-gradient",
    "repeat-radial": "repeating-radial-gradient",
    "repeat-conic": "repeating-conic-gradient",
    "linear-repeat": "repeating-linear-gradient",
    "radial-repeat": "repeating-radial-gradient",
    "conic-repeat": "repeating-conic-gradient",
}


def gradient_value(value: str):
    """``type|direction|stop:color|color|...`` -> a CSS gradient function."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    function = GRADIENT_TYPES.get(parts[0])
    if function is None:
        return None

    direction = []
    stops = []
    for part in parts[1:]:
        if ":" in part:
            stop, color = part.split(":", 1)
            stop = stop.strip()
            color = color.strip()
            if not stop or not color:
                return None
            stops.append(f"{resolve_color(color)} {stop}")
        elif is_color(part):
            stops.append(resolve_color(part))
        else:
            direction.append(part.replace("-", " "))

    if len(stops) < 2:
        return None
    direction_text = " ".join(direction)
    args = ([direction_text] if direction_text else []) + stops
    return f"{function}({', '.join(args)})"


def gradient_list_value(value: str):
    """One or more ``;``-separated gradients joined into a comma list."""
    layers = _split_multi(value)
    if not layers:
        return None
    rendered = []
    for layer in layers:
        gradient = gradient_value(layer)
        if gradient is None:
            return None
        rendered.append(gradient)
    return ", ".join(rendered)


def text_gradient_body(value: str):
    gradient = gradient_list_value(value)
    if gradient is None:
        return None
    return (
        f"background-image:{gradient};"
        "-webkit-background-clip:text;background-clip:text;"
        "color:transparent;"
    )


def border_gradient_body(value: str):
    """Gradient ring that respects ``border-radius`` and transparent surfaces.

    Primary path uses ``background-clip: border-area`` (no pseudo-element, so it
    never collides with the element's own ``::before``). Older browsers that
    lack ``border-area`` fall back to a masked ``::before`` via ``@supports``.
    """
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    width = "2px"
    if is_length(parts[0]):
        width = parts[0]
        parts = parts[1:]
    gradient = gradient_value("|".join(parts))
    if gradient is None:
        return None
    base = f"position:relative;border:{width} solid transparent;"
    gradient_decls = f"--qd-border:{gradient};" + BG_LAYER_DECLS
    fallback = (
        'content:"";position:absolute;inset:0;border-radius:inherit;'
        f"padding:{width};background:{gradient};"
        "-webkit-mask:linear-gradient(#fff 0 0) content-box,"
        "linear-gradient(#fff 0 0);"
        "-webkit-mask-composite:xor;mask-composite:exclude;"
        "pointer-events:none;"
    )
    return ("border-gradient", base, gradient_decls, fallback)


# --- transforms ------------------------------------------------------------
def _angle(value: str) -> str:
    """Bare numbers become degrees (``45`` -> ``45deg``)."""
    if re.fullmatch(r"-?\d+(\.\d+)?", value):
        return value + "deg"
    return value


def rotate_body(value: str) -> str:
    value = value.strip()
    if "|" not in value:
        return f"rotate:{_angle(value)};"
    parts = [part.strip() for part in value.split("|") if part.strip()]
    axes = {"x": "1 0 0", "y": "0 1 0", "z": "0 0 1"}
    if len(parts) == 2 and parts[0] in axes:
        return f"rotate:{axes[parts[0]]} {_angle(parts[1])};"
    if len(parts) == 4:
        return f"rotate:{' '.join(parts[:3])} {_angle(parts[3])};"
    return None


def rotate_axis_body(axis: str, value: str) -> str:
    angle = _angle(value.strip())
    if axis == "x":
        return f"rotate:1 0 0 {angle};"
    if axis == "y":
        return f"rotate:0 1 0 {angle};"
    return f"rotate:0 0 1 {angle};"


def scale_body(value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    return f"scale:{' '.join(parts)};"


def translate_body(value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    return f"translate:{' '.join(parts)};"


def skew_body(value: str):
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    angles = ", ".join(_angle(part) for part in parts)
    return f"transform:skew({angles});"


# --- lists -----------------------------------------------------------------
LIST_POSITIONS = {"inside", "outside"}


def _url_value(value: str) -> str:
    value = value.strip()
    if value == "none" or value.startswith("url("):
        return value
    return f"url({value})"


def _list_image(value: str) -> str:
    return _url_value(value)


def list_img_body(value: str) -> str:
    return f"list-style-image:{_list_image(value)};"


def list_body(value: str):
    """``type|position|image`` in any order -> ``list-style`` shorthand."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    list_type = position = image = None
    for part in parts:
        if part in LIST_POSITIONS:
            position = part
        elif part.startswith("url(") or "/" in part or "." in part:
            image = _list_image(part)
        else:
            list_type = part
    decls = []
    if list_type:
        decls.append(f"list-style-type:{list_type}")
    if position:
        decls.append(f"list-style-position:{position}")
    if image:
        decls.append(f"list-style-image:{image}")
    return ";".join(decls) + ";" if decls else None


# --- background images -----------------------------------------------------
# Every background source writes into the same 3-layer stack so that
# bg-gradient, bg-img and border-gradient compose regardless of class order.
BG_LAYERS = (
    "var(--qd-border, none), var(--qd-image, none), var(--qd-gradient, none)"
)
BG_CLIPS = "border-area, border-box, border-box"
BG_LAYER_DECLS = (
    f"background-image:{BG_LAYERS};"
    f"-webkit-background-clip:{BG_CLIPS};background-clip:{BG_CLIPS};"
)


def bg_img_url_body(value: str) -> str:
    images = _split_multi(value)
    if len(images) > 1:
        urls = ", ".join(_url_value(image) for image in images)
        clips = ", ".join(
            ["border-area"] + ["border-box"] * (len(images) + 1)
        )
        return (
            f"--qd-image:{urls};"
            f"background-image:var(--qd-border, none), {urls}, "
            "var(--qd-gradient, none);"
            f"-webkit-background-clip:{clips};background-clip:{clips};"
        )
    image = _url_value(value)
    return f"--qd-image:{image};" + BG_LAYER_DECLS


# --- filters ---------------------------------------------------------------
FILTER_FUNCTIONS = (
    ("drop-shadow", "drop-shadow"),
    ("hue-rotate", "hue-rotate"),
    ("blur", "blur"),
    ("brightness", "brightness"),
    ("contrast", "contrast"),
    ("grayscale", "grayscale"),
    ("invert", "invert"),
    ("opacity", "opacity"),
    ("saturate", "saturate"),
    ("sepia", "sepia"),
)


def _split_filter_args(raw: str):
    """Split on ``-`` but keep negative numbers (``--`` = separator + minus)."""
    tokens = []
    current = ""
    index = 0
    while index < len(raw):
        char = raw[index]
        if char == "-":
            if index + 1 < len(raw) and raw[index + 1] == "-":
                tokens.append(current)
                current = "-"
                index += 2
                continue
            if current == "":
                current = "-"
                index += 1
                continue
            tokens.append(current)
            current = ""
            index += 1
            continue
        current += char
        index += 1
    tokens.append(current)
    return [token for token in tokens if token]


def _filter_part(part: str) -> str:
    """``blur-4px`` -> ``blur(4px)``; raw ``blur(4px)`` is kept as-is."""
    for alias, function in FILTER_FUNCTIONS:
        if alias == "hue-rotate":
            if not part.startswith("hue-rotate-"):
                continue
            argument = part[len("hue-rotate-") :]
            tokens = _split_filter_args(argument)
            if len(tokens) != 1:
                return None
            angle = tokens[0]
            if re.fullmatch(r"-?\d+(\.\d+)?", angle):
                angle += "deg"
            elif not re.fullmatch(r"-?\d+(\.\d+)?(deg|rad|grad|turn)", angle):
                return None
            return f"{function}({angle})"
        if part == alias:
            return f"{function}(1)"
        if part.startswith(alias + "-"):
            argument = part[len(alias) + 1:]
            return f"{function}({' '.join(_split_filter_args(argument))})"
    if "(" in part:
        return part
    return None


def _filter_body(value: str, prop: str):
    value = value.strip()
    if value == "none":
        return f"{prop}:none;"
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    rendered = []
    for part in parts:
        result = _filter_part(part)
        if result is None:
            return None
        rendered.append(result)
    return f"{prop}:{' '.join(rendered)};"


def filter_body(value: str):
    return _filter_body(value, "filter")


def backdrop_filter_body(value: str):
    return _filter_body(value, "backdrop-filter")


# --- components ------------------------------------------------------------
def _palette_step(value: str):
    if value in COLORS and "-" in value:
        name, _, step = value.rpartition("-")
        if step.isdigit():
            return name, int(step)
    return None, None


def _contrast_text(color: str) -> str:
    match = re.match(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", color)
    if match:
        red, green, blue = (int(channel) for channel in match.groups())
        luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
        return "#111" if luminance > 150 else "#fff"
    return "#fff"


def _color_steps(value: str):
    """Return ``(base, hover, active)`` for a palette key or raw color."""
    base = resolve_color(value)
    name, step = _palette_step(value)
    if name and step:
        hover = COLORS.get(f"{name}-{min(step + 2, 20)}", base)
        active = COLORS.get(f"{name}-{min(step + 4, 20)}", hover)
    else:
        hover = f"color-mix(in srgb, {base}, black 12%)"
        active = f"color-mix(in srgb, {base}, black 24%)"
    return base, hover, active


BUTTON_SIZES = {
    "sm": {"padding": "0.25em 0.6em", "font": "0.75rem", "radius": "0.35rem",
           "gap": "0.3em"},
    "md": {"padding": "0.35em 0.8em", "font": "0.85rem", "radius": "0.45rem",
           "gap": "0.4em"},
    "lg": {"padding": "0.55em 1.15em", "font": "0.95rem", "radius": "0.55rem",
           "gap": "0.5em"},
    "xl": {"padding": "0.75em 1.5em", "font": "1.1rem", "radius": "0.65rem",
           "gap": "0.6em"},
}


def button_body(value: str, size: str = "md"):
    """Bootstrap-like button from a palette color (``btn=red-14``)."""
    value = value.strip()
    sizing = BUTTON_SIZES.get(size, BUTTON_SIZES["md"])
    base, hover, active = _color_steps(value)
    text = _contrast_text(base)

    base_body = (
        "display:inline-flex;align-items:center;justify-content:center;"
        f"gap:{sizing['gap']};padding:{sizing['padding']};"
        f"border-radius:{sizing['radius']};"
        f"border:1px solid rgba(0,0,0,0.08);font-weight:600;"
        f"font-size:{sizing['font']};"
        "line-height:1.2;cursor:pointer;user-select:none;text-decoration:none;"
        "transition:background-color .15s ease,box-shadow .15s ease,"
        "transform .15s ease;"
        f"background-color:{base};color:{text};"
        "box-shadow:0 1px 2px rgba(0,0,0,0.15);"
    )
    hover_body = (
        f"background-color:{hover};transform:translateY(-1px);"
        "box-shadow:0 4px 8px rgba(0,0,0,0.18);"
    )
    active_body = (
        f"background-color:{active};transform:translateY(0);"
        "box-shadow:0 1px 2px rgba(0,0,0,0.15);"
    )
    focus_body = f"outline:2px solid {base};outline-offset:2px;"
    disabled_body = (
        "opacity:0.55;cursor:not-allowed;box-shadow:none;transform:none;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":hover", hover_body),
            (":active", active_body),
            (":focus-visible", focus_body),
            (":disabled", disabled_body),
        ],
    )


def _with_alpha(color: str, alpha: float) -> str:
    match = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", color)
    if match:
        red, green, blue = match.groups()
        return f"rgba({red},{green},{blue},{alpha})"
    match = re.fullmatch(r"#([0-9a-fA-F]{3,8})", color)
    if match:
        digits = match.group(1)
        if len(digits) == 3:
            digits = "".join(char * 2 for char in digits)
        if len(digits) >= 6:
            red = int(digits[0:2], 16)
            green = int(digits[2:4], 16)
            blue = int(digits[4:6], 16)
            return f"rgba({red},{green},{blue},{alpha})"
    percent = round(alpha * 100)
    return f"color-mix(in srgb, {color} {percent}%, transparent)"


def button_glass_body(value: str, size: str = "md"):
    """Frosted-glass button: translucent tint + backdrop blur."""
    value = value.strip()
    sizing = BUTTON_SIZES.get(size, BUTTON_SIZES["md"])
    base = resolve_color(value)
    text = _contrast_text(base)
    background = _with_alpha(base, 0.18)
    background_hover = _with_alpha(base, 0.28)
    background_active = _with_alpha(base, 0.22)
    border = _with_alpha(base, 0.35)

    base_body = (
        "display:inline-flex;align-items:center;justify-content:center;"
        f"gap:{sizing['gap']};padding:{sizing['padding']};"
        f"border-radius:{sizing['radius']};border:1px solid {border};"
        f"font-weight:600;font-size:{sizing['font']};line-height:1.2;"
        "cursor:pointer;user-select:none;text-decoration:none;"
        "transition:background-color .2s ease,box-shadow .2s ease,"
        "transform .2s ease,backdrop-filter .2s ease;"
        f"background-color:{background};color:{text};"
        "-webkit-backdrop-filter:blur(12px) saturate(140%);"
        "backdrop-filter:blur(12px) saturate(140%);"
        "box-shadow:0 4px 20px rgba(0,0,0,0.12),"
        "inset 0 1px 0 rgba(255,255,255,0.25);"
    )
    hover_body = (
        f"background-color:{background_hover};"
        "-webkit-backdrop-filter:blur(16px) saturate(150%);"
        "backdrop-filter:blur(16px) saturate(150%);"
        "transform:translateY(-1px);"
        "box-shadow:0 8px 24px rgba(0,0,0,0.16),"
        "inset 0 1px 0 rgba(255,255,255,0.3);"
    )
    active_body = (
        f"background-color:{background_active};transform:translateY(0);"
    )
    focus_body = f"outline:2px solid {base};outline-offset:2px;"
    disabled_body = (
        "opacity:0.55;cursor:not-allowed;box-shadow:none;transform:none;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":hover", hover_body),
            (":active", active_body),
            (":focus-visible", focus_body),
            (":disabled", disabled_body),
        ],
    )


def container_body(value: str) -> str:
    """A centered container. ``100%`` means full width with no cap."""
    if value == CONTAINER_FULL:
        return "width:100%;margin-left:auto;margin-right:auto;"
    max_width = CONTAINERS.get(value, value)
    return (
        f"width:100%;max-width:{max_width};"
        "margin-left:auto;margin-right:auto;"
    )


# --- form controls ---------------------------------------------------------
CONTROL_SIZES = {
    "sm": {"padding": "0.25em 0.55em", "font": "0.75rem", "radius": "0.35rem"},
    "md": {"padding": "0.35em 0.7em", "font": "0.85rem", "radius": "0.45rem"},
    "lg": {"padding": "0.55em 0.85em", "font": "0.95rem", "radius": "0.55rem"},
    "xl": {"padding": "0.75em 1em", "font": "1.1rem", "radius": "0.65rem"},
}

# Check/radio/switch/range are sized in ``em``; scaling their font-size scales
# the whole control. ``md`` stays at 1rem so the default look is unchanged.
TOGGLE_FONTS = {
    "sm": "0.75rem",
    "md": "0.85rem",
    "lg": "1rem",
    "xl": "1.2rem",
}


def _ring(color: str) -> str:
    return _with_alpha(color, 0.25)


def _svg_icon(svg: str) -> str:
    return f'url("data:image/svg+xml,{quote(svg, safe="")}")'


def _check_icon(color: str) -> str:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
        f'<path fill="none" stroke="{color}" stroke-width="2.5" '
        'stroke-linecap="round" stroke-linejoin="round" d="M3 8.5l3 3 7-7"/>'
        "</svg>"
    )
    return _svg_icon(svg)


def _arrow_icon(color: str) -> str:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12">'
        f'<path fill="none" stroke="{color}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" d="M2 4l4 4 4-4"/>'
        "</svg>"
    )
    return _svg_icon(svg)


def _text_control_base(sizing, extra: str = "") -> str:
    return (
        "display:block;width:100%;box-sizing:border-box;outline:none;"
        f"padding:{sizing['padding']};font-size:{sizing['font']};"
        f"line-height:1.4;border-radius:{sizing['radius']};"
        "border:1px solid rgba(0,0,0,0.15);background-color:#fff;color:#111;"
        "transition:border-color .15s ease,box-shadow .15s ease;"
        + extra
    )


def _text_control_parts(sizing, base: str):
    focus = f"border-color:{base};box-shadow:0 0 0 3px {_ring(base)};"
    disabled = (
        "opacity:0.55;cursor:not-allowed;background-color:#f3f4f6;"
    )
    return focus, disabled


def input_text_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    sizing = CONTROL_SIZES.get(size, CONTROL_SIZES["md"])
    focus, disabled = _text_control_parts(sizing, base)
    return (
        "component",
        [
            ("", _text_control_base(sizing)),
            (":focus", focus),
            ("::placeholder", "color:rgba(0,0,0,0.45);"),
            (":disabled", disabled),
        ],
    )


def input_area_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    sizing = CONTROL_SIZES.get(size, CONTROL_SIZES["md"])
    focus, disabled = _text_control_parts(sizing, base)
    return (
        "component",
        [
            ("", _text_control_base(sizing, "resize:vertical;min-height:6em;")),
            (":focus", focus),
            ("::placeholder", "color:rgba(0,0,0,0.45);"),
            (":disabled", disabled),
        ],
    )


def input_select_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    sizing = CONTROL_SIZES.get(size, CONTROL_SIZES["md"])
    focus, disabled = _text_control_parts(sizing, base)
    extra = (
        "appearance:none;-webkit-appearance:none;padding-right:2.2em;"
        f"background-image:{_arrow_icon('#6b7280')};"
        "background-repeat:no-repeat;background-position:right 0.75em center;"
        "background-size:0.9em;"
    )
    return (
        "component",
        [
            ("", _text_control_base(sizing, extra)),
            (":focus", focus),
            (":disabled", disabled),
        ],
    )


def input_check_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    text = _contrast_text(base)
    font = TOGGLE_FONTS.get(size, TOGGLE_FONTS["md"])
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "display:inline-block;vertical-align:middle;"
        f"font-size:{font};width:1.15em;height:1.15em;"
        "margin:0;border:1px solid rgba(0,0,0,0.25);border-radius:0.3em;"
        "background-color:#fff;cursor:pointer;outline:none;"
        "transition:background-color .15s,border-color .15s,box-shadow .15s;"
    )
    checked = (
        f"background-color:{base};border-color:{base};"
        f"background-image:{_check_icon(text)};"
        "background-repeat:no-repeat;background-position:center;"
        "background-size:72%;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":checked", checked),
            (":focus-visible", f"box-shadow:0 0 0 3px {_ring(base)};"),
            (":disabled", "opacity:0.55;cursor:not-allowed;"),
        ],
    )


def input_radio_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    font = TOGGLE_FONTS.get(size, TOGGLE_FONTS["md"])
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "display:inline-block;vertical-align:middle;"
        f"font-size:{font};width:1.15em;height:1.15em;"
        "margin:0;border:1px solid rgba(0,0,0,0.25);border-radius:50%;"
        "background-color:#fff;cursor:pointer;outline:none;"
        "transition:background-color .15s,border-color .15s,box-shadow .15s;"
    )
    checked = (
        f"background-color:{base};border-color:{base};"
        "box-shadow:inset 0 0 0 0.28em #fff;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":checked", checked),
            (":focus-visible", f"box-shadow:0 0 0 3px {_ring(base)};"),
            (":disabled", "opacity:0.55;cursor:not-allowed;"),
        ],
    )


def input_switch_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    font = TOGGLE_FONTS.get(size, TOGGLE_FONTS["md"])
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "display:inline-block;vertical-align:middle;"
        f"font-size:{font};width:2.2em;height:1.2em;"
        "margin:0;border:none;border-radius:999px;"
        "background-color:#d1d5db;cursor:pointer;outline:none;"
        "background-image:radial-gradient(circle at center,"
        "#fff 0.44em,transparent 0.45em);"
        "background-repeat:no-repeat;background-size:0.9em 0.9em;"
        "background-position:0.15em center;"
        "transition:background-color .2s ease,background-position .2s ease,"
        "box-shadow .2s ease;"
    )
    return (
        "component",
        [
            ("", base_body),
            (
                ":checked",
                f"background-color:{base};"
                "background-position:1.15em center;",
            ),
            (":focus-visible", f"box-shadow:0 0 0 3px {_ring(base)};"),
            (":disabled", "opacity:0.55;cursor:not-allowed;"),
        ],
    )


def input_range_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    font = TOGGLE_FONTS.get(size, TOGGLE_FONTS["md"])
    base_body = (
        "appearance:none;-webkit-appearance:none;width:100%;height:0.45em;"
        f"font-size:{font};border-radius:999px;background-color:#e5e7eb;"
        "cursor:pointer;outline:none;"
    )
    thumb = (
        "appearance:none;-webkit-appearance:none;width:1.1em;height:1.1em;"
        f"border-radius:50%;background-color:{base};border:2px solid #fff;"
        "box-shadow:0 1px 3px rgba(0,0,0,0.3);cursor:pointer;"
    )
    moz_thumb = (
        "width:1.1em;height:1.1em;border-radius:50%;"
        f"background-color:{base};border:2px solid #fff;"
        "box-shadow:0 1px 3px rgba(0,0,0,0.3);cursor:pointer;"
    )
    return (
        "component",
        [
            ("", base_body),
            ("::-webkit-slider-thumb", thumb),
            ("::-moz-range-thumb", moz_thumb),
            (":focus-visible", f"box-shadow:0 0 0 3px {_ring(base)};"),
            (":disabled", "opacity:0.55;cursor:not-allowed;"),
        ],
    )


def input_file_body(value: str, size: str = "md"):
    base, hover, _active = _color_steps(value.strip())
    text = _contrast_text(base)
    sizing = CONTROL_SIZES.get(size, CONTROL_SIZES["md"])
    base_body = (
        "display:block;width:100%;box-sizing:border-box;outline:none;"
        f"padding:0.35em;font-size:{sizing['font']};line-height:1.4;"
        f"border-radius:{sizing['radius']};"
        "border:1px solid rgba(0,0,0,0.15);background-color:#fff;color:#111;"
        "cursor:pointer;transition:border-color .15s ease,box-shadow .15s ease;"
    )
    button = (
        "font:inherit;font-weight:600;margin-right:0.75em;"
        f"padding:0.4em 0.9em;border:0;border-radius:{sizing['radius']};"
        f"background-color:{base};color:{text};cursor:pointer;"
        "transition:background-color .15s ease;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":focus", f"border-color:{base};box-shadow:0 0 0 3px {_ring(base)};"),
            ("::file-selector-button", button),
            ("::file-selector-button:hover", f"background-color:{hover};"),
            (":disabled", "opacity:0.55;cursor:not-allowed;"),
        ],
    )


def input_color_body(value: str, size: str = "md"):
    base, _hover, _active = _color_steps(value.strip())
    sizing = CONTROL_SIZES.get(size, CONTROL_SIZES["md"])
    radius = sizing["radius"]
    inner = f"calc({radius} - 0.15em)"
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "width:3em;height:2.4em;padding:0.15em;"
        f"border:1px solid rgba(0,0,0,0.15);border-radius:{radius};"
        "background-color:#fff;cursor:pointer;outline:none;"
        "transition:border-color .15s ease,box-shadow .15s ease;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":focus", f"border-color:{base};box-shadow:0 0 0 3px {_ring(base)};"),
            ("::-webkit-color-swatch-wrapper", "padding:0;"),
            ("::-webkit-color-swatch", f"border:none;border-radius:{inner};"),
            ("::-moz-color-swatch", f"border:none;border-radius:{inner};"),
            (":disabled", "opacity:0.55;cursor:not-allowed;"),
        ],
    )


INPUT_BUILDERS = {
    "input-text": input_text_body,
    "input-area": input_area_body,
    "input-select": input_select_body,
    "input-check": input_check_body,
    "input-radio": input_radio_body,
    "input-switch": input_switch_body,
    "input-range": input_range_body,
    "input-file": input_file_body,
    "input-color": input_color_body,
}


def input_body(kind: str, value: str, size: str = "md"):
    builder = INPUT_BUILDERS.get(kind)
    return builder(value, size) if builder else None


# --- layout & box ----------------------------------------------------------
def inset_body(value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    return f"inset:{' '.join(parts)};"


def inset_axis_body(axis: str, value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    first = parts[0]
    second = parts[-1]
    if axis == "x":
        return f"left:{first};right:{second};"
    return f"top:{first};bottom:{second};"


def isolate_body(value: str) -> str:
    value = value.strip()
    if value in ("1", "true", "isolate"):
        return "isolation:isolate;"
    if value in ("0", "false", "auto"):
        return "isolation:auto;"
    return f"isolation:{value};"


OBJECT_FITS = ("scale-down", "cover", "contain", "fill", "none")


def _object_parts(value: str):
    if "|" in value:
        return [part.strip() for part in value.split("|") if part.strip()]
    for fit in OBJECT_FITS:
        if value == fit:
            return [fit]
        if value.startswith(fit + "-"):
            rest = [part for part in value[len(fit) + 1:].split("-") if part]
            return [fit] + rest
    return [part for part in value.split("-") if part]


def object_body(value: str):
    """``cover`` or ``cover-center-30%`` -> object-fit + object-position."""
    parts = _object_parts(value.strip())
    if not parts:
        return None
    fit = parts[0]
    position = " ".join(parts[1:])
    body = f"object-fit:{fit};"
    if position:
        body += f"object-position:{position};"
    return body


CLIP_TYPES = ("polygon", "circle", "ellipse", "inset", "path", "url", "none")


def _clip_tokens(value: str):
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None, []
    first = parts[0]
    clip_type = None
    tokens = []
    for name in CLIP_TYPES:
        if first == name:
            clip_type = name
            break
        if first.startswith(name + "-"):
            clip_type = name
            tokens = _split_filter_args(first[len(name) + 1:])
            break
    if clip_type is None:
        return None, []
    tokens.extend(parts[1:])
    return clip_type, tokens


def clip_body(value: str):
    """``polygon-...``, ``circle-50%``, ``inset-0|round|12px``, ..."""
    clip_type, tokens = _clip_tokens(value.strip())
    if clip_type is None:
        return None
    if clip_type == "none":
        return "clip-path:none;"
    if clip_type == "polygon":
        if len(tokens) % 2 == 0:
            pairs = [
                f"{tokens[index]} {tokens[index + 1]}"
                for index in range(0, len(tokens), 2)
            ]
            argument = ", ".join(pairs)
        else:
            argument = " ".join(tokens)
        return f"clip-path:polygon({argument});"
    if clip_type in ("circle", "ellipse"):
        return f"clip-path:{clip_type}({' '.join(tokens)});"
    if clip_type == "inset":
        if "round" in tokens:
            index = tokens.index("round")
            offsets = " ".join(tokens[:index])
            radius = " ".join(tokens[index + 1:])
            return f"clip-path:inset({offsets} round {radius});"
        return f"clip-path:inset({' '.join(tokens)});"
    return f"clip-path:{clip_type}({' '.join(tokens)});"


def divide_body(side: str, value: str):
    """Border between children: ``divide=1px|slate-6``."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    width = parts[0] if parts else "1px"
    color = resolve_color(parts[1]) if len(parts) > 1 else "currentColor"
    return (
        "component",
        [("> * + *", f"border-{side}:{width} solid {color};")],
    )


def ring_body(value: str) -> str:
    """Layout-safe highlight ring drawn with box-shadow."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    width = "2px"
    color = "currentColor"
    for part in parts:
        if is_color(part):
            color = resolve_color(part)
        elif is_length(part):
            width = part
    return f"box-shadow:0 0 0 {width} {color};"


def border_spacing_body(value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    return f"border-spacing:{' '.join(parts)};"


# --- table component (one class on <table>, styles descendants) ------------
TABLE_SIZES = {
    "sm": {"padding": "0.35em 0.6em", "font": "0.85rem"},
    "md": {"padding": "0.6em 0.9em", "font": "0.95rem"},
    "lg": {"padding": "0.85em 1.2em", "font": "1.05rem"},
}


def table_body(value: str):
    """Base table skin from one accent color (``table=slate-6``)."""
    base = resolve_color(value.strip())
    text = _contrast_text(base)
    return (
        "component",
        [
            (
                "",
                "width:100%;border-collapse:collapse;font-size:0.95rem;"
                "overflow:hidden;",
            ),
            (
                " th",
                "padding:0.6em 0.9em;text-align:start;font-weight:600;"
                f"background-color:{base};color:{text};"
                f"border-bottom:2px solid {base};",
            ),
            (
                " td",
                f"padding:0.6em 0.9em;border-bottom:1px solid {base};",
            ),
        ],
    )


def table_strip_body(value: str):
    """Zebra rows: ``table-strip=c1|c2`` (single color tints odd rows only)."""
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    odd = resolve_color(parts[0])
    items = [
        (" tbody tr:nth-child(odd)", f"background-color:{odd};"),
    ]
    if len(parts) > 1:
        even = resolve_color(parts[1])
        items.append(
            (" tbody tr:nth-child(even)", f"background-color:{even};")
        )
    return ("component", items)


def table_hover_body(value: str):
    color = resolve_color(value.strip())
    return ("component", [(" tbody tr:hover", f"background-color:{color};")])


def table_border_body(value: str):
    color = resolve_color(value.strip())
    decl = f"border:1px solid {color};"
    return ("component", [(" th", decl), (" td", decl)])


def table_size_body(value: str):
    sizing = TABLE_SIZES.get(value.strip())
    if sizing is None:
        return None
    return (
        "component",
        [
            ("", f"font-size:{sizing['font']};"),
            (" th", f"padding:{sizing['padding']};"),
            (" td", f"padding:{sizing['padding']};"),
        ],
    )


def space_body(side: str, value: str):
    """Margin between children (works on any container, unlike ``gap``)."""
    return ("component", [("> * + *", f"margin-{side}:{value.strip()};")])


def reader_body(value: str):
    value = value.strip()
    if value == "screen-only":
        return (
            "position:absolute;width:1px;height:1px;padding:0;margin:-1px;"
            "overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0;"
        )
    if value in ("visible", "not-screen-only"):
        return (
            "position:static;width:auto;height:auto;padding:0;margin:0;"
            "overflow:visible;clip:auto;white-space:normal;border:0;"
        )
    return None


