"""Grid values for the ``grid`` preset and ``grid-*`` utilities.

Preset form (``grid=``):
* ``grid=3``          -> three equal columns
* ``grid=2x3``        -> two columns, three rows
* ``grid=auto-200px`` -> auto-fit columns with a 200px minimum
* ``grid=center``     -> single-cell centered grid

Property utilities use the same token vocabulary as flex where it makes sense.
"""

GRID_JUSTIFY = {
    "start": "start",
    "center": "center",
    "end": "end",
    "between": "space-between",
    "around": "space-around",
    "evenly": "space-evenly",
    "stretch": "stretch",
}

GRID_ALIGN = {
    "start": "start",
    "center": "center",
    "end": "end",
    "stretch": "stretch",
}

GRID_FLOW = {
    "row": "row",
    "col": "column",
    "column": "column",
    "dense": "dense",
    "row-dense": "row dense",
    "col-dense": "column dense",
    "column-dense": "column dense",
}


def grid_preset_body(value: str):
    value = value.strip()
    if value == "center":
        return "display:grid;place-items:center;box-sizing:border-box;"
    if value.startswith("auto-"):
        minimum = value[len("auto-"):]
        return (
            "display:grid;box-sizing:border-box;"
            f"grid-template-columns:repeat(auto-fit,minmax({minimum},1fr));"
        )
    if "x" in value:
        columns, _, rows = value.partition("x")
        if columns.isdigit() and rows.isdigit():
            return (
                "display:grid;box-sizing:border-box;"
                f"grid-template-columns:repeat({columns},minmax(0,1fr));"
                f"grid-template-rows:repeat({rows},minmax(0,1fr));"
            )
        return None
    if value.isdigit():
        return (
            "display:grid;box-sizing:border-box;"
            f"grid-template-columns:repeat({value},minmax(0,1fr));"
        )
    return None


def grid_template_body(prop: str, value: str) -> str:
    """``grid-cols=1fr|2fr`` -> ``grid-template-columns:1fr 2fr``."""
    return f"{prop}:{value.replace('|', ' ')};"


def grid_flow_body(value: str) -> str:
    return f"grid-auto-flow:{GRID_FLOW.get(value.strip(), value.strip())};"


def grid_justify_body(value: str) -> str:
    return f"justify-content:{GRID_JUSTIFY.get(value.strip(), value.strip())};"


def grid_content_body(value: str) -> str:
    return f"align-content:{GRID_JUSTIFY.get(value.strip(), value.strip())};"


def grid_align_body(prop: str, value: str) -> str:
    return f"{prop}:{GRID_ALIGN.get(value.strip(), value.strip())};"


def grid_line_body(prop: str, value: str) -> str:
    """``grid-col=2`` -> ``grid-column:span 2 / span 2``; raw lines pass through."""
    value = value.strip()
    if value.isdigit():
        return f"{prop}:span {value} / span {value};"
    return f"{prop}:{value};"


def column_body(value: str) -> str:
    """``col=2`` -> a 2/12 column without turning the element into flex.

    This is the Bootstrap-style column primitive: it only sets width/flex
    basis, so normal block children fill it. Compose it with ``flex=col`` when
    the column itself also needs to be a flex container.
    """
    value = value.strip()
    if value.isdigit():
        percent = f"{int(value) / 12 * 100:.6f}%"
        return (
            f"flex:0 0 {percent};width:{percent};max-width:{percent};"
            "min-width:0;box-sizing:border-box;"
        )
    if value == "auto":
        return (
            "flex:1 1 0%;width:auto;max-width:100%;"
            "min-width:0;box-sizing:border-box;"
        )
    if value in ("full", "100%"):
        return (
            "flex:0 0 100%;width:100%;max-width:100%;"
            "min-width:0;box-sizing:border-box;"
        )
    return (
        f"flex:0 0 {value};width:{value};max-width:{value};"
        "min-width:0;box-sizing:border-box;"
    )
