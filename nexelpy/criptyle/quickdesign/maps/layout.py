"""Layout values for the ``container`` and ``flex`` utilities.

Written in the utility form, e.g. ``container=sm`` or
``flex=col-center-start``.

Axis order (project convention, deliberately different from Bootstrap and from
CSS ``flex``): the **first** token positions the **X** axis, the **second**
positions the **Y** axis.
"""

CONTAINERS = {
    "sm": "640px",
    "md": "768px",
    "lg": "1024px",
    "ws": "1280px",
    "ul": "1536px",
    "uw": "1920px",
}

CONTAINER_FULL = "100%"

JUSTIFY = {
    "start": "flex-start",
    "center": "center",
    "end": "flex-end",
    "between": "space-between",
    "around": "space-around",
    "evenly": "space-evenly",
}

ALIGN = {
    "start": "flex-start",
    "center": "center",
    "end": "flex-end",
    "stretch": "stretch",
    "baseline": "baseline",
}

# Row main axis is X, so X takes the justify (space-*) values.
ROW_X = JUSTIFY
ROW_Y = ALIGN

# Column main axis is Y, so Y takes the justify values.
# The first token still means X, so for a column it maps to align-items.
COL_X = ALIGN
COL_Y = JUSTIFY


def _decls(items):
    return ";".join(items) + ";"


def _row_base():
    return ["display:flex", "flex-direction:row", "flex-wrap:wrap",
            "width:100%", "box-sizing:border-box",
            "align-content:flex-start"]


def _col_base():
    return ["display:flex", "flex-direction:column", "flex:0 0 auto",
            "width:auto", "max-width:none", "min-width:0",
            "box-sizing:border-box", "align-content:flex-start"]


def build_flex():
    flex = {}

    flex["row"] = _decls(_row_base() + ["justify-content:flex-start",
                                        "align-items:flex-start"])
    for x_token, x_value in ROW_X.items():
        for y_token, y_value in ROW_Y.items():
            flex[f"row-{x_token}-{y_token}"] = _decls(
                _row_base() + [f"justify-content:{x_value}",
                               f"align-items:{y_value}"]
            )

    flex["col"] = _decls(_col_base() + ["justify-content:flex-start",
                                        "align-items:flex-start"])

    for x_token, x_value in COL_X.items():
        for y_token, y_value in COL_Y.items():
            flex[f"col-{x_token}-{y_token}"] = _decls(
                _col_base() + [f"justify-content:{y_value}",
                               f"align-items:{x_value}"]
            )

    return flex


FLEX = build_flex()
