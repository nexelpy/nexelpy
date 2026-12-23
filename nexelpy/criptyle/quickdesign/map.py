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
from contextvars import ContextVar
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


# Units that scale with ``response-scale``. Percentages and viewport units are
# excluded on purpose (scaling them changes their meaning), and ``em`` is
# excluded because it already follows the element's font-size.
SCALABLE_UNITS = "px|pt|pc|rem|cm|mm|in"
SCALABLE_LENGTH_RE = re.compile(
    rf"^-?\d+(?:\.\d+)?(?:{SCALABLE_UNITS})$"
)
SCALABLE_TOKEN_RE = re.compile(
    rf"(?<![\w.-])(-?\d+(?:\.\d+)?(?:{SCALABLE_UNITS}))(?![\w-])"
)
SCALABLE_FUNC_RE = re.compile(r"^(?:calc|clamp|min|max)\(", re.IGNORECASE)
SCALE_VAR = "var(--qd-scale,1)"
SCALE_ENABLED = ContextVar("qd_scale_enabled", default=False)


def scale_value(value: str) -> str:
    """Multiply a CSS length by ``--qd-scale`` (defaults to 1).

    Only absolute/root-relative units are scaled (``px``, ``pt``, ``pc``,
    ``rem``, ``cm``, ``mm``, ``in``). Inside ``calc()`` / ``clamp()`` /
    ``min()`` / ``max()`` only the scalable length tokens are wrapped, so
    percentages and viewport units inside the expression stay intact.
    """
    value = value.strip()
    if not value or not SCALE_ENABLED.get():
        return value
    if SCALABLE_LENGTH_RE.match(value):
        return f"calc({value} * {SCALE_VAR})"
    if SCALABLE_FUNC_RE.match(value):
        return SCALABLE_TOKEN_RE.sub(
            lambda match: f"calc({match.group(1)} * {SCALE_VAR})",
            value,
        )
    return value


def scale_parts(value: str, sep: str = " ") -> str:
    """Scale each ``|``-separated part and join them with ``sep``."""
    parts = [
        scale_value(part.strip())
        for part in value.split("|")
        if part.strip()
    ]
    return sep.join(parts)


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
        offsets = " ".join(
            scale_value(part) for part in SHADOW_DEFAULT_OFFSETS.split()
        )
        blur = scale_value(SHADOW_DEFAULT_BLUR)
        return (
            f"{offsets} {blur} "
            f"{resolve_color(value)}"
        )
    if is_length(value):
        return (
            f"0 {scale_value(_length_px(value))} "
            f"{scale_value(SHADOW_DEFAULT_BLUR)} "
            f"{SHADOW_DEFAULT_COLOR}"
        )
    return None


def _shadow_body(value: str, prop: str):
    """Build a (possibly multi-layer) box-shadow/text-shadow declaration.

    Layers are joined with ``;`` -> ``box-shadow: layer1, layer2`` so a
    neomorphism-style double shadow fits in a single class::

        sh=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff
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
    body = " ".join(scale_value(_length_px(part)) for part in parts)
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
                decls.append(f"{side}-width:{scale_value(width)}")
            if style:
                decls.append(f"{side}-style:{style}")
            if color:
                decls.append(f"{side}-color:{color}")
            if side == "outline" and offset:
                decls.append(f"outline-offset:{scale_value(offset)}")
        return ";".join(decls) + ";" if decls else None
    if value in BORDER_STYLES:
        return "".join(f"{side}-style:{value};" for side in prefixes)
    if is_color(value):
        color = resolve_color(value)
        return "".join(
            f"{side}-color:{color};{side}-style:solid;" for side in prefixes
        )
    return "".join(
        f"{side}-width:{scale_value(value)};{side}-style:solid;"
        for side in prefixes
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
        decls.append(f"text-decoration-thickness:{scale_value(thickness)}")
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
        decls.append(f"text-underline-offset:{scale_value(offset)}")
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
            decls.append(f"font-size:{scale_value(part)}")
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
    return f"columns:{' '.join(scale_value(part) for part in parts)};"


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
        decls.append(f"font-size:{scale_value(size)}")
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
    return (
        f"translate:"
        f"{' '.join(scale_value(_length_px(part)) for part in parts)};"
    )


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


def button_body(value: str):
    """Bootstrap-like button from a palette color (``btn=red-14``).

    Sizing is driven by ``font-size`` (default ``1rem``); padding, gap and
    radius use ``em`` so ``btn-size=...`` scales the whole button.
    """
    value = value.strip()
    base, hover, active = _color_steps(value)
    text = _contrast_text(base)

    base_body = (
        "display:inline-flex;align-items:center;justify-content:center;"
        "gap:0.4em;padding:0.45em 0.9em;border-radius:0.5em;"
        "border:1px solid rgba(0,0,0,0.08);font-weight:600;"
        f"font-size:{scale_value('1rem')};"
        "line-height:1.2;cursor:pointer;user-select:none;text-decoration:none;"
        "transition:background-color .15s ease,box-shadow .15s ease;"
        f"background-color:{base};color:{text};"
        "box-shadow:0 1px 2px rgba(0,0,0,0.15);"
    )
    hover_body = (
        f"background-color:{hover};"
        "box-shadow:0 4px 8px rgba(0,0,0,0.18);"
    )
    active_body = (
        f"background-color:{active};"
        "box-shadow:0 1px 2px rgba(0,0,0,0.15);"
    )
    focus_body = f"outline:2px solid {base};outline-offset:2px;"
    disabled_body = "opacity:0.55;cursor:not-allowed;box-shadow:none;"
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


def button_glass_body(value: str, level: int = 0):
    """Glass button: same skeleton as ``btn`` with a glassy background.

    ``level`` is 0 (no blur, transparent background) or 1..10 (blur steps).
    The chosen color only tints the background and colors the border; hover
    adds a light tint and switches the text to the chosen color.
    """
    value = value.strip()
    base = resolve_color(value)
    tint = _with_alpha(base, 0.08)
    tint_hover = _with_alpha(base, 0.16)
    tint_active = _with_alpha(base, 0.12)
    background = tint if level else "transparent"
    blur = level * 0.35
    saturate = 100 + level * 10
    backdrop = ""
    if level:
        backdrop = (
            f"-webkit-backdrop-filter:blur({scale_value(f'{blur}px')}) "
            f"saturate({saturate}%);"
            f"backdrop-filter:blur({scale_value(f'{blur}px')}) "
            f"saturate({saturate}%);"
        )

    base_body = (
        "display:inline-flex;align-items:center;justify-content:center;"
        "gap:0.4em;padding:0.45em 0.9em;border-radius:0.5em;"
        f"border:{scale_value('1px')} solid {base};font-weight:600;"
        f"font-size:{scale_value('1rem')};"
        "line-height:1.2;cursor:pointer;user-select:none;text-decoration:none;"
        "transition:background-color .2s ease,box-shadow .2s ease,"
        "color .2s ease;"
        f"background-color:{background};color:var(--qd-fg);"
        f"{backdrop}"
        "box-shadow:0 1px 2px rgba(0,0,0,0.15);"
    )
    hover_body = (
        f"background-color:{tint_hover};color:{base};"
        "box-shadow:0 4px 8px rgba(0,0,0,0.18);"
    )
    active_body = (
        f"background-color:{tint_active};color:{base};"
        "box-shadow:0 1px 2px rgba(0,0,0,0.15);"
    )
    focus_body = f"outline:2px solid {base};outline-offset:2px;"
    disabled_body = "opacity:0.55;cursor:not-allowed;box-shadow:none;"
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


def button_neu_body(value: str, mode: str = "raised"):
    """Neumorphic button (``btn-neu=1..10`` or any CSS length).

    The background stays transparent so the parent surface shows through.
    Light/dark shadow colors come from the theme tokens ``neu-shadow`` and
    ``neu-highlight``. ``mode`` is ``raised`` (default) or ``inset``.
    """
    raw = value.strip()
    if re.fullmatch(r"\d+", raw):
        level = max(1, min(10, int(raw)))
        distance = f"{level}px"
    elif is_length(raw):
        distance = raw
    else:
        return None
    shadow = "var(--qd-neu-shadow)"
    highlight = "var(--qd-neu-highlight)"
    distance_var = "var(--qd-neu-d)"

    def scaled(factor: float) -> str:
        if factor == 1:
            return distance_var
        if factor == -1:
            return f"calc({distance_var} * -1)"
        return f"calc({distance_var} * {factor})"

    def shadow_decl(offset: float, blur: float, inset: bool = False) -> str:
        prefix = "inset " if inset else ""
        move = scaled(offset)
        opposite = scaled(-offset)
        spread = scaled(blur)
        return (
            f"box-shadow:{prefix}{move} {move} {spread} {shadow},"
            f"{prefix}{opposite} {opposite} {spread} {highlight};"
        )

    if mode == "inset":
        base_shadow = shadow_decl(1, 2, inset=True)
        hover_shadow = shadow_decl(0.6, 1.2, inset=True)
        active_shadow = shadow_decl(0.4, 0.8, inset=True)
    else:
        base_shadow = shadow_decl(1, 2)
        hover_shadow = shadow_decl(0.6, 1.2)
        active_shadow = shadow_decl(0.6, 1.2, inset=True)

    base_body = (
        "display:inline-flex;align-items:center;justify-content:center;"
        "gap:0.4em;padding:0.45em 0.9em;border-radius:0.5em;border:0;"
        f"font-weight:600;font-size:{scale_value('1rem')};"
        "line-height:1.2;cursor:pointer;"
        "user-select:none;text-decoration:none;"
        "transition:background-color .15s ease,box-shadow .15s ease;"
        "background-color:transparent;color:var(--qd-fg);"
        f"--qd-neu-d:{scale_value(distance)};"
        f"{base_shadow}"
    )
    hover_body = (
        "background-color:transparent;color:var(--qd-fg);"
        f"{hover_shadow}"
    )
    active_body = (
        "background-color:transparent;color:var(--qd-fg);"
        f"{active_shadow}"
    )
    focus_body = "outline:2px solid var(--qd-primary);outline-offset:2px;"
    disabled_body = "opacity:0.55;cursor:not-allowed;box-shadow:none;"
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


def neu_container_body(value: str, mode: str = "raised"):
    """Neumorphic surface for cards/sections (``neu=1..10`` or a CSS length).

    The background stays transparent so the parent surface shows through.
    ``mode`` is ``raised`` (default) or ``inset``.
    """
    raw = value.strip()
    if re.fullmatch(r"\d+", raw):
        level = max(1, min(10, int(raw)))
        distance = f"{level}px"
    elif is_length(raw):
        distance = raw
    else:
        return None
    shadow = "var(--qd-neu-shadow)"
    highlight = "var(--qd-neu-highlight)"
    d = "var(--qd-neu-d)"
    prefix = "inset " if mode == "inset" else ""
    box = (
        f"{prefix}{d} {d} calc({d} * 2) {shadow},"
        f"{prefix}calc({d} * -1) calc({d} * -1) calc({d} * 2) {highlight}"
    )
    return (
        f"box-sizing:border-box;border-radius:{scale_value('1rem')};border:0;"
        "background-color:transparent;"
        f"--qd-neu-d:{scale_value(distance)};"
        f"box-shadow:{box};"
        "transition:box-shadow .15s ease;"
    )


def glass_container_body(value: str):
    """Glassmorphic surface for cards/sections (``glass=1..10``)."""
    raw = value.strip()
    if not re.fullmatch(r"\d+", raw):
        return None
    level = max(1, min(10, int(raw)))
    blur = level * 0.35
    saturate = 100 + level * 10
    return (
        f"box-sizing:border-box;border-radius:{scale_value('1rem')};"
        f"border:{scale_value('1px')} solid "
        "color-mix(in srgb, var(--qd-line), transparent 40%);"
        "background-color:color-mix(in srgb, var(--qd-surface), transparent 55%);"
        f"-webkit-backdrop-filter:blur({scale_value(f'{blur}px')}) "
        f"saturate({saturate}%);"
        f"backdrop-filter:blur({scale_value(f'{blur}px')}) "
        f"saturate({saturate}%);"
        "box-shadow:0 4px 16px rgba(0,0,0,0.12);"
        "transition:background-color .2s ease,box-shadow .2s ease;"
    )


# --- form controls ---------------------------------------------------------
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


def _text_control_base(
    sizing,
    extra: str = "",
    border: str | None = None,
    background: str = "#fff",
    color: str = "#111",
) -> str:
    border_decl = border if border is not None else "1px solid rgba(0,0,0,0.15)"
    return (
        "display:block;width:100%;box-sizing:border-box;outline:none;"
        f"padding:{sizing['padding']};"
        f"font-size:{scale_value(sizing['font'])};"
        f"line-height:1.4;border-radius:{sizing['radius']};"
        f"border:{border_decl};background-color:{background};color:{color};"
        "transition:border-color .15s ease,box-shadow .15s ease,"
        "background-color .15s ease;"
        + extra
    )


def _text_control_parts(sizing, base: str):
    focus = f"border-color:{base};box-shadow:0 0 0 3px {_ring(base)};"
    disabled = (
        "opacity:0.55;cursor:not-allowed;background-color:#f3f4f6;"
    )
    return focus, disabled


INPUT_TEXT_SIZING = {
    "padding": "0.45em 0.9em",
    "font": "1rem",
    "radius": "0.5em",
}

INPUT_SHADOW = "0 1px 2px rgba(0,0,0,0.15)"
NEU_INSET_SHADOW = (
    "inset var(--qd-neu-d) var(--qd-neu-d)"
    " calc(var(--qd-neu-d) * 2) var(--qd-neu-shadow),"
    "inset calc(var(--qd-neu-d) * -1) calc(var(--qd-neu-d) * -1)"
    " calc(var(--qd-neu-d) * 2) var(--qd-neu-highlight)"
)


def _neu_parts(value: str, mode: str = "raised"):
    raw = value.strip()
    if re.fullmatch(r"\d+", raw):
        level = max(1, min(10, int(raw)))
        distance = f"{level}px"
    elif is_length(raw):
        distance = raw
    else:
        return None
    shadow = "var(--qd-neu-shadow)"
    highlight = "var(--qd-neu-highlight)"
    distance_var = "var(--qd-neu-d)"

    def scaled(factor: float) -> str:
        if factor == 1:
            return distance_var
        if factor == -1:
            return f"calc({distance_var} * -1)"
        return f"calc({distance_var} * {factor})"

    def shadow_decl(
        offset: float,
        blur: float,
        inset: bool = False,
        strong: bool = False,
    ) -> str:
        prefix = "inset " if inset else ""
        move = scaled(offset)
        opposite = scaled(-offset)
        spread = scaled(blur)
        shadow_color = (
            "color-mix(in srgb, var(--qd-neu-shadow), black 10%)"
            if strong else shadow
        )
        highlight_color = (
            "color-mix(in srgb, var(--qd-neu-highlight), white 10%)"
            if strong else highlight
        )
        return (
            f"{prefix}{move} {move} {spread} {shadow_color},"
            f"{prefix}{opposite} {opposite} {spread} {highlight_color}"
        )

    raised = shadow_decl(1, 2)
    inset = shadow_decl(1, 2, inset=True)
    if mode == "inset":
        base_shadow = inset
        focus_shadow = shadow_decl(1, 2, inset=True, strong=True)
        checked_shadow = raised
    else:
        base_shadow = raised
        focus_shadow = inset
        checked_shadow = inset
    return distance, base_shadow, focus_shadow, checked_shadow


def _input_variant(
    base: str,
    variant: str = "normal",
    level: int = 0,
    mode: str = "raised",
    neu_value: str = "",
):
    if variant == "glass":
        tint = _with_alpha(base, 0.08)
        tint_hover = _with_alpha(base, 0.16)
        background = tint if level else "transparent"
        blur = level * 0.35
        saturate = 100 + level * 10
        backdrop = ""
        if level:
            backdrop = (
                f"-webkit-backdrop-filter:blur({scale_value(f'{blur}px')}) "
                f"saturate({saturate}%);"
                f"backdrop-filter:blur({scale_value(f'{blur}px')}) "
                f"saturate({saturate}%);"
            )
        return {
            "border": f"1px solid {base}",
            "background": background,
            "color": "var(--qd-fg)",
            "shadow": INPUT_SHADOW,
            "extra": backdrop,
            "focus_bg": tint_hover,
            "focus_shadow": f"0 0 0 3px {_ring(base)},{INPUT_SHADOW}",
            "checked_shadow": None,
            "placeholder": "var(--qd-muted)",
            "tint": tint,
            "tint_hover": tint_hover,
            "neu": False,
        }
    if variant == "neu":
        parts = _neu_parts(neu_value, mode)
        if parts is None:
            return None
        distance, base_shadow, focus_shadow, checked_shadow = parts
        return {
            "border": "0",
            "background": "transparent",
            "color": "var(--qd-fg)",
            "shadow": base_shadow,
            "extra": f"--qd-neu-d:{scale_value(distance)};",
            "focus_bg": None,
            "focus_shadow": focus_shadow,
            "checked_shadow": checked_shadow,
            "placeholder": "var(--qd-muted)",
            "tint": "transparent",
            "tint_hover": "transparent",
            "neu": True,
        }
    return {
        "border": f"1px solid {base}",
        "background": "#fff",
        "color": "#111",
        "shadow": INPUT_SHADOW,
        "extra": "",
        "focus_bg": None,
        "focus_shadow": f"0 0 0 3px {_ring(base)},{INPUT_SHADOW}",
        "checked_shadow": None,
        "placeholder": "rgba(0,0,0,0.45)",
        "tint": "#fff",
        "tint_hover": "#fff",
        "neu": False,
    }


def _input_focus(base: str, variant: str, v: dict) -> str:
    parts = []
    if variant != "neu":
        parts.append(f"border-color:{base}")
        if v["focus_bg"]:
            parts.append(f"background-color:{v['focus_bg']}")
    else:
        parts.append("outline:none")
    parts.append(f"box-shadow:{v['focus_shadow']}")
    if variant != "neu":
        parts.append("outline:none")
    return ";".join(parts) + ";"


def _input_disabled(v: dict) -> str:
    if v["neu"]:
        return "opacity:0.55;cursor:not-allowed;box-shadow:none;"
    return "opacity:0.55;cursor:not-allowed;background-color:#f3f4f6;"


def _input_base_color(value: str, variant: str):
    if variant == "neu":
        return _color_steps("primary")
    return _color_steps(value.strip())


def input_text_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    sizing = INPUT_TEXT_SIZING
    return (
        "component",
        [
            ("", _text_control_base(
                sizing,
                extra=f"box-shadow:{v['shadow']};{v['extra']}",
                border=v["border"],
                background=v["background"],
                color=v["color"],
            )),
            (":focus", _input_focus(base, variant, v)),
            ("::placeholder", f"color:{v['placeholder']};"),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_area_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    sizing = INPUT_TEXT_SIZING
    return (
        "component",
        [
            ("", _text_control_base(
                sizing,
                extra=(
                    "resize:vertical;min-height:6em;"
                    f"box-shadow:{v['shadow']};{v['extra']}"
                ),
                border=v["border"],
                background=v["background"],
                color=v["color"],
            )),
            (":focus", _input_focus(base, variant, v)),
            ("::placeholder", f"color:{v['placeholder']};"),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_select_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    sizing = INPUT_TEXT_SIZING
    arrow_color = base if base.startswith(("rgb(", "#")) else "#6b7280"
    if variant == "normal":
        picker_bg = "#fff"
        picker_border = f"1px solid {base}"
        picker_shadow = "0 4px 12px rgba(0,0,0,0.15)"
        option_bg = "#fff"
        option_color = "#111"
        option_hover_bg = _with_alpha(base, 0.08)
        option_checked_bg = _with_alpha(base, 0.15)
    elif variant == "glass":
        picker_bg = _with_alpha(base, 0.08)
        picker_border = f"1px solid {base}"
        picker_shadow = "0 8px 24px rgba(0,0,0,0.18)"
        option_bg = "transparent"
        option_color = "var(--qd-fg)"
        option_hover_bg = _with_alpha(base, 0.12)
        option_checked_bg = _with_alpha(base, 0.20)
    else:
        picker_bg = "var(--qd-surface)"
        picker_border = "0"
        picker_shadow = NEU_INSET_SHADOW
        option_bg = "transparent"
        option_color = "var(--qd-fg)"
        option_hover_bg = "var(--qd-surface-2)"
        option_checked_bg = "var(--qd-surface-2)"
    extra = (
        "appearance:base-select;-webkit-appearance:base-select;"
        "padding-right:2.2em;"
        f"background-image:{_arrow_icon(arrow_color)};"
        "background-repeat:no-repeat;background-position:right 0.75em center;"
        f"background-size:0.9em;box-shadow:{v['shadow']};{v['extra']}"
    )
    return (
        "component",
        [
            ("", _text_control_base(
                sizing,
                extra=extra,
                border=v["border"],
                background=v["background"],
                color=v["color"],
            )),
            (":focus", _input_focus(base, variant, v)),
            (
                "::picker(select)",
                "appearance:base-select;-webkit-appearance:base-select;"
                f"background-color:{picker_bg};color:{option_color};"
                f"border:{picker_border};border-radius:{sizing['radius']};"
                f"box-shadow:{picker_shadow};padding:0.25em;"
                "position-area:bottom;position-try-fallbacks:none;"
                f"{v['extra']}",
            ),
            ("::picker-icon", "display:none;"),
            (
                " option",
                f"background-color:{option_bg};color:{option_color};"
                "padding:0.35em 0.6em;",
            ),
            (
                " option:hover",
                f"background-color:{option_hover_bg};color:{option_color};",
            ),
            (
                " option:checked",
                f"background-color:{option_checked_bg};color:{option_color};",
            ),
            (
                " optgroup",
                f"background-color:{option_bg};color:{option_color};"
                "font-weight:600;",
            ),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_check_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    text = _contrast_text(base)
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "display:inline-block;vertical-align:middle;"
        f"font-size:{scale_value('1rem')};width:1.15em;height:1.15em;"
        f"margin:0;border:{v['border']};border-radius:0.3em;"
        f"background-color:{v['background']};cursor:pointer;outline:none;"
        f"box-shadow:{v['shadow']};{v['extra']}"
        "transition:background-color .15s,border-color .15s,box-shadow .15s;"
    )
    if variant == "neu":
        checked = f"box-shadow:{v['checked_shadow']};"
    else:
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
            (":focus-visible", f"box-shadow:{v['focus_shadow']};"),
            (":checked", checked),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_radio_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "display:inline-block;vertical-align:middle;"
        f"font-size:{scale_value('1rem')};width:1.15em;height:1.15em;"
        f"margin:0;border:{v['border']};border-radius:50%;"
        f"background-color:{v['background']};cursor:pointer;outline:none;"
        f"box-shadow:{v['shadow']};{v['extra']}"
        "transition:background-color .15s,border-color .15s,box-shadow .15s;"
    )
    if variant == "neu":
        checked = f"box-shadow:{v['checked_shadow']};"
    else:
        checked = (
            f"background-color:{base};border-color:{base};"
            "box-shadow:inset 0 0 0 0.28em #fff;"
        )
    return (
        "component",
        [
            ("", base_body),
            (":focus-visible", f"box-shadow:{v['focus_shadow']};"),
            (":checked", checked),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_switch_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    track_bg = v["background"] if variant != "normal" else "#d1d5db"
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "display:inline-block;vertical-align:middle;"
        f"font-size:{scale_value('1rem')};width:2.2em;height:1.2em;"
        f"margin:0;border:{v['border']};border-radius:999px;"
        f"background-color:{track_bg};cursor:pointer;outline:none;"
        "background-image:radial-gradient(circle at center,"
        "#fff 0.44em,transparent 0.45em);"
        "background-repeat:no-repeat;background-size:0.9em 0.9em;"
        "background-position:0.15em center;"
        f"box-shadow:{v['shadow']};{v['extra']}"
        "transition:background-color .2s ease,background-position .2s ease,"
        "box-shadow .2s ease;"
    )
    if variant == "neu":
        checked = (
            "background-position:1.15em center;"
            f"box-shadow:{v['checked_shadow']};"
        )
    else:
        checked = (
            f"background-color:{base};background-position:1.15em center;"
        )
    return (
        "component",
        [
            ("", base_body),
            (":focus-visible", f"box-shadow:{v['focus_shadow']};"),
            (":checked", checked),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_range_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    track_bg = v["background"] if variant != "normal" else "#e5e7eb"
    base_body = (
        "appearance:none;-webkit-appearance:none;width:100%;height:0.45em;"
        f"font-size:{scale_value('1rem')};border-radius:999px;"
        f"border:{v['border']};background-color:{track_bg};"
        f"box-shadow:{v['shadow']};{v['extra']}"
        "cursor:pointer;outline:none;"
    )
    if variant == "neu":
        thumb = (
            "appearance:none;-webkit-appearance:none;"
            "width:1.1em;height:1.1em;border-radius:50%;"
            "background-color:var(--qd-surface);border:0;"
            f"box-shadow:{v['shadow']};cursor:pointer;"
        )
        moz_thumb = (
            "width:1.1em;height:1.1em;border-radius:50%;"
            "background-color:var(--qd-surface);border:0;"
            f"box-shadow:{v['shadow']};cursor:pointer;"
        )
    else:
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
            (":focus-visible", f"box-shadow:{v['focus_shadow']};"),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_file_body(value: str, size: str = "md", variant: str = "normal"):
    base, hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    text = _contrast_text(base)
    sizing = {"padding": "0.35em", "font": "1rem", "radius": "0.5em"}
    base_body = _text_control_base(
        sizing,
        extra=(
            f"cursor:pointer;box-shadow:{v['shadow']};{v['extra']}"
        ),
        border=v["border"],
        background=v["background"],
        color=v["color"],
    )
    if variant == "neu":
        button_bg = "var(--qd-surface)"
        button_color = "var(--qd-fg)"
        button_shadow = NEU_INSET_SHADOW
        button_hover_bg = "var(--qd-surface)"
    else:
        button_bg = base
        button_color = text
        button_shadow = "none"
        button_hover_bg = hover
    button = (
        "font:inherit;font-weight:600;margin-right:0.75em;"
        f"padding:0.4em 0.9em;border:0;border-radius:{sizing['radius']};"
        f"background-color:{button_bg};color:{button_color};cursor:pointer;"
        f"box-shadow:{button_shadow};"
        "transition:background-color .15s ease,box-shadow .15s ease;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":focus", _input_focus(base, variant, v)),
            ("::file-selector-button", button),
            ("::file-selector-button:hover", f"background-color:{button_hover_bg};"),
            (":disabled", _input_disabled(v)),
        ],
    )


def input_color_body(value: str, size: str = "md", variant: str = "normal"):
    base, _hover, _active = _input_base_color(value, variant)
    v = _input_variant(
        base,
        variant,
        level=size if variant == "glass" else 0,
        mode=size if variant == "neu" else "raised",
        neu_value=value,
    )
    if v is None:
        return None
    radius = INPUT_TEXT_SIZING["radius"]
    inner = f"calc({radius} - 0.15em)"
    base_body = (
        "appearance:none;-webkit-appearance:none;box-sizing:border-box;"
        "width:3em;height:2.4em;padding:0.15em;"
        f"border:{v['border']};border-radius:{radius};"
        f"background-color:{v['background']};cursor:pointer;outline:none;"
        f"box-shadow:{v['shadow']};{v['extra']}"
        "transition:border-color .15s ease,box-shadow .15s ease;"
    )
    return (
        "component",
        [
            ("", base_body),
            (":focus", _input_focus(base, variant, v)),
            ("::-webkit-color-swatch-wrapper", "padding:0;"),
            ("::-webkit-color-swatch", f"border:none;border-radius:{inner};"),
            ("::-moz-color-swatch", f"border:none;border-radius:{inner};"),
            (":disabled", _input_disabled(v)),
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
    variant = "normal"
    base_kind = kind
    if kind.endswith("-glass"):
        base_kind = kind[:-6]
        variant = "glass"
    elif kind.endswith("-neu"):
        base_kind = kind[:-4]
        variant = "neu"
    builder = INPUT_BUILDERS.get(base_kind)
    if not builder:
        return None
    if variant == "normal":
        return builder(value, size)
    return builder(value, size, variant)


# --- layout & box ----------------------------------------------------------
def inset_body(value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    return f"inset:{' '.join(scale_value(part) for part in parts)};"


def inset_axis_body(axis: str, value: str) -> str:
    parts = [part.strip() for part in value.split("|") if part.strip()]
    if not parts:
        return None
    first = scale_value(parts[0])
    second = scale_value(parts[-1])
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
    width = scale_value(parts[0]) if parts else scale_value("1px")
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
            width = scale_value(part)
    return f"box-shadow:0 0 0 {width} {color};"


RULE_STYLE_ALIASES = {
    "dash": "dashed",
    "dot": "dotted",
}


def rule_body(axis: str, value: str) -> str:
    """Horizontal/vertical rule: ``thickness|length|color|style``.

    ``hr`` draws a top border on a block of the given width; ``vr`` draws a
    left border on a block of the given height. Parts are detected, so they
    may appear in any order and any tail may be omitted.
    """
    thickness = "1px"
    length = "100%"
    color = resolve_color("line")
    style = "solid"
    lengths = []
    for part in (p.strip() for p in value.split("|") if p.strip()):
        part = RULE_STYLE_ALIASES.get(part, part)
        if is_color(part):
            color = resolve_color(part)
        elif part in BORDER_STYLES:
            style = part
        elif is_length(part):
            lengths.append(part)
    if lengths:
        thickness = lengths[0]
    if len(lengths) > 1:
        length = lengths[1]
    thickness = scale_value(thickness)
    length = scale_value(length)

    if style == "solid":
        if axis == "h":
            return (
                f"width:{length};height:{thickness};border:0;"
                f"background-color:{color};"
            )
        return (
            f"height:{length};width:{thickness};border:0;"
            f"background-color:{color};"
        )
    if axis == "h":
        return (
            f"width:{length};border-width:0;border-style:none;"
            f"border-top:{thickness} {style} {color};"
        )
    return (
        f"height:{length};width:0;border-width:0;border-style:none;"
        f"border-left:{thickness} {style} {color};"
    )


def rule_gradient_body(axis: str, value: str) -> str:
    """Override an ``hr``/``vr`` color with a gradient (painted as background)."""
    gradient = gradient_value(value)
    if gradient is None:
        return None
    return f"background-image:{gradient};"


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
                "width:100%;border-collapse:collapse;"
                f"font-size:{scale_value('0.95rem')};"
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
            ("", f"font-size:{scale_value(sizing['font'])};"),
            (" th", f"padding:{sizing['padding']};"),
            (" td", f"padding:{sizing['padding']};"),
        ],
    )


def space_body(side: str, value: str):
    """Margin between children (works on any container, unlike ``gap``)."""
    return (
        "component",
        [("> * + *", f"margin-{side}:{scale_value(value.strip())};")],
    )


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


def circle_body(value: str):
    raw = value.strip()
    if raw == "auto":
        return (
            "aspect-ratio:1/1;border-radius:50%;overflow:hidden;"
            "display:inline-flex;align-items:center;justify-content:center;"
            "text-align:center;object-fit:cover;"
        )
    if not is_length(raw):
        return None
    size = scale_value(_length_px(raw))
    return (
        f"width:{size};height:{size};aspect-ratio:1/1;"
        "border-radius:50%;overflow:hidden;"
        "display:inline-flex;align-items:center;justify-content:center;"
        "text-align:center;object-fit:cover;"
    )


POPUP_POSITIONS = {
    "top": ("top", "center"),
    "bottom": ("bottom", "center"),
    "left": ("left", "center"),
    "right": ("right", "center"),
    "start-start": ("top", "start"),
    "start-center": ("left", "center"),
    "start-end": ("bottom", "start"),
    "center-start": ("top", "center"),
    "center-end": ("bottom", "center"),
    "end-start": ("top", "end"),
    "end-center": ("right", "center"),
    "end-end": ("bottom", "end"),
    "start-top": ("top", "start"),
    "center-top": ("top", "center"),
    "end-top": ("top", "end"),
    "start-bottom": ("bottom", "start"),
    "center-bottom": ("bottom", "center"),
    "end-bottom": ("bottom", "end"),
}


def popup_body(value: str):
    position = POPUP_POSITIONS.get(value.strip())
    if position is None:
        return None
    edge, align = position
    size = f"var(--qd-popup-size,{scale_value('0.6rem')})"
    offset = f"var(--qd-popup-offset,{scale_value('0.75rem')})"
    half = f"calc({size} * -0.5)"
    if edge == "top":
        if align == "start":
            place = f"top:{half};left:{offset};"
        elif align == "end":
            place = f"top:{half};right:{offset};"
        else:
            place = f"top:{half};left:calc(50% - {size} / 2);"
    elif edge == "bottom":
        if align == "start":
            place = f"bottom:{half};left:{offset};"
        elif align == "end":
            place = f"bottom:{half};right:{offset};"
        else:
            place = f"bottom:{half};left:calc(50% - {size} / 2);"
    elif edge == "left":
        place = f"left:{half};top:calc(50% - {size} / 2);"
    else:
        place = f"right:{half};top:calc(50% - {size} / 2);"
    triangle = (
        'content:"";position:absolute;pointer-events:none;'
        f"width:{size};height:{size};background-color:inherit;"
        f"transform:rotate(45deg);{place}"
    )
    return (
        "component",
        [
            ("", "position:relative;"),
            ("::before", triangle),
        ],
    )


def mask_body(value: str) -> str:
    """``mask=<url>`` -> paint the element's background through an image mask."""
    url = value.strip()
    return (
        f'-webkit-mask-image:url("{url}");mask-image:url("{url}");'
        "-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;"
        "-webkit-mask-position:center;mask-position:center;"
        "-webkit-mask-size:contain;mask-size:contain;"
    )


def svg_url_body(value: str) -> str:
    """``svg-url=<url>`` -> an SVG icon rendered as a mask tinted by currentColor."""
    url = value.strip()
    return (
        "display:inline-block;background-color:currentColor;"
        f'-webkit-mask-image:url("{url}");mask-image:url("{url}");'
        "-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;"
        "-webkit-mask-position:center;mask-position:center;"
        "-webkit-mask-size:contain;mask-size:contain;"
        "width:1em;height:1em;"
    )


def svg_color_body(value: str) -> str:
    """``svg-color=<url|var(...)|*>`` -> a colorable mask icon.

    ``*`` / ``1`` uses ``var(--svg-url)`` so the icon URL can be supplied
    dynamically via inline style. A ``var(...)`` value is used as-is; anything
    else is treated as a URL.
    """
    raw = value.strip()
    if raw in ("*", "1", "all"):
        image = "var(--svg-url)"
    elif raw.startswith("var("):
        image = raw
    else:
        image = f'url("{raw}")'
    return (
        "display:inline-block;background-color:currentColor;"
        f"-webkit-mask-image:{image};mask-image:{image};"
        "-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;"
        "-webkit-mask-position:center;mask-position:center;"
        "-webkit-mask-size:contain;mask-size:contain;"
        "width:1em;height:1em;"
    )


def svg_size_body(value: str):
    """``svg-size=<n>`` or ``svg-size=<w>&<h>`` -> width and height together."""
    parts = [part.strip() for part in re.split(r"[&|]", value) if part.strip()]
    if len(parts) == 1:
        size = scale_value(parts[0])
        return f"width:{size};height:{size};"
    if len(parts) != 2:
        return None
    return (
        f"width:{scale_value(parts[0])};"
        f"height:{scale_value(parts[1])};"
    )


TRANSITION_PRESETS = {
    "none": "none",
    "fast": "all 150ms ease",
    "normal": "all 200ms ease",
    "slow": "all 300ms ease",
    "all": "all 200ms ease",
    "colors": (
        "color 200ms ease,background-color 200ms ease,"
        "border-color 200ms ease,box-shadow 200ms ease"
    ),
    "transform": (
        "transform 200ms ease,scale 200ms ease,"
        "rotate 200ms ease,translate 200ms ease"
    ),
    "scale": "scale 200ms ease",
    "rotate": "rotate 200ms ease",
    "translate": "translate 200ms ease",
    "shadow": "box-shadow 200ms ease",
    "opacity": "opacity 200ms ease",
}

TRANSITION_PROPERTY_ALIASES = {
    "bg": "background-color",
    "t": "color",
    "sh": "box-shadow",
    "br": "border-radius",
}

TRANSITION_TIME_RE = re.compile(r"^-?\d+(\.\d+)?(ms|s)$")


def transition_body(value: str):
    raw = value.strip()
    if raw in TRANSITION_PRESETS:
        return f"transition:{TRANSITION_PRESETS[raw]};"
    layers = []
    for layer in raw.split(";"):
        layer = layer.strip()
        if not layer:
            continue
        parts = [part.strip() for part in layer.split("|")]
        if len(parts) == 1:
            first = parts[0]
            if TRANSITION_TIME_RE.match(first):
                layers.append(f"all {first} ease")
            else:
                prop = TRANSITION_PROPERTY_ALIASES.get(first, first)
                layers.append(_transition_layer(prop, "200ms", "ease", ""))
            continue
        if len(parts) > 4:
            return None
        prop = TRANSITION_PROPERTY_ALIASES.get(parts[0], parts[0])
        duration = parts[1] if len(parts) > 1 and parts[1] else "200ms"
        easing = parts[2] if len(parts) > 2 and parts[2] else "ease"
        delay = parts[3] if len(parts) > 3 and parts[3] else ""
        layers.append(_transition_layer(prop, duration, easing, delay))
    if not layers:
        return None
    return f"transition:{','.join(layers)};"


def _transition_layer(prop: str, duration: str, easing: str, delay: str):
    if prop == "transform":
        props = ["transform", "scale", "rotate", "translate"]
    elif prop == "colors":
        props = ["color", "background-color", "border-color", "box-shadow"]
    else:
        props = [prop]
    suffix = f" {delay}" if delay else ""
    return ",".join(
        f"{name} {duration} {easing}{suffix}" for name in props
    )


