from __future__ import annotations

import ast
import json
import re
import textwrap
from pathlib import Path

from .errors import NtgBuildError
from .highlight.render import render_code
from .parser import (
    Comment,
    FuncDef,
    Node,
    Params,
    RawLine,
    Tag,
    WidgetCall,
    split_params,
)

INDENT = "    "
LIST_TAGS = {"ul", "ol"}
RENDERER_PARAM = "__nexel__"
CODE_ARG_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s*/\s*([A-Za-z0-9_+-]+)\s*=(.*)$", re.S
)


def _py_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _py_text(value: str) -> str:
    """String literal for tag text, upgrading to an f-string on ``{...}``."""
    literal = json.dumps(value, ensure_ascii=False)
    if "{" in value:
        return "f" + literal
    return literal


def _flatten_attrs(attrs: str) -> str:
    """Collapse a multi-line attribute group onto a single line.

    Whitespace outside string literals is folded to single spaces; quoted
    text is preserved verbatim. Single-line attributes pass through
    untouched.
    """
    if "\n" not in attrs:
        return attrs
    out: list[str] = []
    quote = None
    index = 0
    total = len(attrs)
    pending_space = False
    while index < total:
        char = attrs[index]
        if quote is not None:
            out.append(char)
            if char == "\\" and index + 1 < total:
                out.append(attrs[index + 1])
                index += 2
                continue
            if char == quote:
                quote = None
            index += 1
            continue
        if char in ("'", '"'):
            if pending_space and out and out[-1] != " ":
                out.append(" ")
            pending_space = False
            quote = char
            out.append(char)
            index += 1
            continue
        if char in " \t\r\n":
            pending_space = True
            index += 1
            continue
        if pending_space and out and out[-1] != " ":
            out.append(" ")
        pending_space = False
        out.append(char)
        index += 1
    return "".join(out).strip()


def _call(node: Tag, renderer: str) -> str:
    arguments: list[str] = []
    if node.text:
        arguments.append(_py_text(node.text))
    if node.attrs is not None:
        arguments.append(_flatten_attrs(node.attrs))
    return f"{renderer}.{node.name}({', '.join(arguments)})"


def _call_without_text(node: Tag, renderer: str) -> str:
    arguments = [_flatten_attrs(node.attrs)] if node.attrs is not None else []
    return f"{renderer}.{node.name}({', '.join(arguments)})"


def _highlight_argument(value: str, lang: str, colors, node: WidgetCall) -> str:
    """Turn a literal string argument into a highlighted HTML literal."""
    try:
        text = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        raise NtgBuildError(
            "code argument must be a valid string literal so it can be "
            "highlighted at build time; use triple quotes for content that "
            "contains quotes, e.g. name/lang=\"\"\"...\"\"\"",
            path=None,
            line=node.line,
        )
    if not isinstance(text, str):
        raise NtgBuildError(
            "code argument must be a string literal",
            path=None,
            line=node.line,
        )
    text = textwrap.dedent(text).strip("\n")
    return _py_string(render_code(text, lang=lang, colors=colors))


def _widget_call(node: WidgetCall, renderer: str, colors) -> str:
    attrs = node.attrs.strip() if node.attrs else ""
    suffix = f"{RENDERER_PARAM}={renderer}"

    parts = split_params(attrs) if attrs else []
    if any(CODE_ARG_RE.match(part.strip()) for part in parts):
        rebuilt: list[str] = []
        for part in parts:
            segment = part.strip()
            match = CODE_ARG_RE.match(segment)
            if match is not None:
                name, lang, value = (
                    match.group(1),
                    match.group(2),
                    match.group(3).strip(),
                )
                value = _highlight_argument(value, lang, colors, node)
                rebuilt.append(f"{name}={value}")
                continue
            rebuilt.append(segment)
        attrs = ", ".join(rebuilt)

    if attrs:
        return f"{node.name}({attrs}, {suffix})"
    return f"{node.name}({suffix})"


class _Renderer:
    def __init__(self, colors=None, renderer_name="x"):
        self.colors = colors
        self.renderer_name = renderer_name
        self.lines: list[str] = []

    def render_children(self, children: list[Node], level: int, parent_name):
        index = 0
        while index < len(children):
            node = children[index]
            if isinstance(node, (Params, FuncDef)):
                index += 1
                continue
            if (
                isinstance(node, Tag)
                and node.name == "li"
                and parent_name not in LIST_TAGS
            ):
                index = self._render_list_run(children, index, level)
                continue
            self.render_node(node, level, parent_name)
            index += 1

    def _render_list_run(self, children: list[Node], start: int, level: int) -> int:
        run: list[Node] = []
        index = start
        while index < len(children):
            node = children[index]
            if isinstance(node, Tag) and node.name == "li":
                run.append(node)
                index += 1
                continue
            if isinstance(node, Comment) and self._next_is_li(children, index + 1):
                run.append(node)
                index += 1
                continue
            break

        self.lines.append(f"{INDENT * level}with {self.renderer_name}.ul():")
        for node in run:
            self.render_node(node, level + 1, "ul")
        return index

    @staticmethod
    def _next_is_li(children: list[Node], start: int) -> bool:
        for node in children[start:]:
            if isinstance(node, Comment):
                continue
            return isinstance(node, Tag) and node.name == "li"
        return False

    def render_node(self, node: Node, level: int, parent_name):
        pad = INDENT * level
        if isinstance(node, Comment):
            self.lines.append(f"{pad}{node.raw.strip()}")
            return

        if isinstance(node, RawLine):
            self.lines.append(f"{pad}{node.text}")
            if node.children:
                self.render_children(node.children, level + 1, None)
            return

        if isinstance(node, WidgetCall):
            self.lines.append(
                f"{pad}{_widget_call(node, self.renderer_name, self.colors)}"
            )
            return

        if node.name == "code" and node.lang:
            self._render_highlighted_code(node, level, parent_name)
            return

        call = _call(node, self.renderer_name)
        if node.children:
            self.lines.append(f"{pad}with {call}:")
            self.render_children(node.children, level + 1, node.name)
        else:
            self.lines.append(f"{pad}{call}")

    def _render_highlighted_code(self, node: Tag, level: int, parent_name):
        pad = INDENT * level
        renderer = self.renderer_name
        if not node.text:
            self.lines.append(f"{pad}{_call(node, renderer)}")
            return
        placeholder = node.text.strip()
        if re.fullmatch(r"\{\s*[A-Za-z_][A-Za-z0-9_]*\s*\}", placeholder):
            raise NtgBuildError(
                "cannot highlight a runtime placeholder at build time; "
                "annotate the argument at the call site "
                "(name/lang=\"...\") or use plain 'code:...'",
                path=None,
                line=node.line,
            )
        highlighted = render_code(
            node.text,
            lang=node.lang,
            colors=self.colors,
        )
        code_call = _call_without_text(node, renderer)
        if parent_name == "pre":
            self.lines.append(f"{pad}with {code_call}:")
            self.lines.append(
                f"{pad}{INDENT}{renderer}.raw_html({_py_string(highlighted)})"
            )
        else:
            self.lines.append(f"{pad}with {renderer}.pre():")
            self.lines.append(f"{pad}{INDENT}with {code_call}:")
            self.lines.append(
                f"{pad}{INDENT * 2}{renderer}.raw_html("
                f"{_py_string(highlighted)})"
            )


def function_name_for(path) -> str:
    stem = Path(path).stem
    import keyword

    if not stem.isidentifier() or keyword.iskeyword(stem):
        raise NtgBuildError(
            f"file name {stem!r} is not a valid Python function name",
            path=path,
        )
    return stem


def has_highlighted_code(nodes: list[Node]) -> bool:
    for node in nodes:
        if isinstance(node, (FuncDef, RawLine)):
            if has_highlighted_code(node.children):
                return True
        elif isinstance(node, Tag):
            if node.name == "code" and node.lang and node.text:
                return True
            if has_highlighted_code(node.children):
                return True
    return False


def _funcdef_signature(node: FuncDef) -> str:
    """Copy ``def name(params)`` verbatim, adding the renderer argument."""
    params = node.params.strip()
    if params:
        return f"def {node.name}({params}, {RENDERER_PARAM}):"
    return f"def {node.name}({RENDERER_PARAM}):"


def _render_funcdef(node: FuncDef, colors) -> list[str]:
    renderer = _Renderer(colors=colors, renderer_name=RENDERER_PARAM)
    renderer.render_children(node.children, level=1, parent_name=None)
    lines = [_funcdef_signature(node)]
    lines.extend(renderer.lines or [f"{INDENT}pass"])
    return lines


def generate(
    nodes: list[Node],
    function_name: str,
    colors=None,
    css_href=None,
) -> str:
    renderer = _Renderer(colors=colors)
    renderer.render_children(nodes, level=1, parent_name=None)

    params = next((node for node in nodes if isinstance(node, Params)), None)
    signature = f"({params.raw})" if params and params.raw else "()"
    funcdef_list = [node for node in nodes if isinstance(node, FuncDef)]

    lines = ["from nexelpy import Plugin", ""]
    for funcdef in funcdef_list:
        lines.extend(_render_funcdef(funcdef, colors))
        lines.append("")
    lines.append(f"async def {function_name}{signature}:")
    lines.append(f"{INDENT}x = Plugin(__file__)")
    if css_href and has_highlighted_code(nodes):
        lines.append(
            f"{INDENT}x.link(parent=x.headTag, rel=\"stylesheet\", "
            f"href=x.url({_py_string(css_href)}))"
        )
    lines.extend(renderer.lines)
    lines.append(f"{INDENT}return x.RESPONSE()")
    return "\n".join(lines) + "\n"
