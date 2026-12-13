"""Shared QuickDesign color palette.

Every color is a light-to-dark ramp of 20 steps. ``slate`` is the achromatic
version (saturation 0) and therefore spans white to black.
"""

STEPS = 20
LIGHT = 0.97
DARK = 0.08

# color name -> (hue, saturation)
HUES = {
    "red": (0, 0.85),
    "orange": (28, 0.93),
    "brown": (24, 0.52),
    "yellow": (48, 0.92),
    "lime": (80, 0.72),
    "green": (140, 0.68),
    "teal": (176, 0.62),
    "blue": (214, 0.85),
    "navy": (232, 0.55),
    "sky": (199, 0.88),
    "magenta": (300, 0.84),
    "violet": (268, 0.84),
    "purple": (286, 0.70),
    "pink": (330, 0.82),
    "slate": (215, 0.0),
}


def _hue_to_rgb(p, q, t):
    if t < 0:
        t += 1
    if t > 1:
        t -= 1
    if t < 1 / 6:
        return p + (q - p) * 6 * t
    if t < 1 / 2:
        return q
    if t < 2 / 3:
        return p + (q - p) * (2 / 3 - t) * 6
    return p


def hsl_to_rgb(hue, saturation, lightness):
    if saturation == 0:
        red = green = blue = lightness
    else:
        h = (hue % 360) / 360.0
        if lightness < 0.5:
            q = lightness * (1 + saturation)
        else:
            q = lightness + saturation - lightness * saturation
        p = 2 * lightness - q
        red = _hue_to_rgb(p, q, h + 1 / 3)
        green = _hue_to_rgb(p, q, h)
        blue = _hue_to_rgb(p, q, h - 1 / 3)
    return tuple(round(channel * 255) for channel in (red, green, blue))


def _lightness_at(index):
    return LIGHT + (DARK - LIGHT) * (index / (STEPS - 1))


def build_scales():
    colors = {}
    for name, (hue, saturation) in HUES.items():
        for index in range(STEPS):
            red, green, blue = hsl_to_rgb(hue, saturation, _lightness_at(index))
            colors[f"{name}-{index + 1}"] = f"rgb({red},{green},{blue})"
    return colors


COLORS = build_scales()

# Short names (no shade number) point at the mid, fully-saturated color.
BASE_COLORS = {}
for _name, (_hue, _saturation) in HUES.items():
    _red, _green, _blue = hsl_to_rgb(_hue, _saturation, 0.5)
    BASE_COLORS[_name] = f"rgb({_red},{_green},{_blue})"

COLORS.update(BASE_COLORS)

# CSS-wide color keywords that should behave like palette entries everywhere
# (border, outline, text-color, fill, ...).
COLORS["transparent"] = "transparent"
COLORS["currentColor"] = "currentColor"
COLORS["current"] = "currentColor"
