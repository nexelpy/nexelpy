from __future__ import annotations

import ast
import keyword
import re
import textwrap
from dataclasses import dataclass, field

from .errors import NtgSyntaxError

TAG_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*(?:/[A-Za-z0-9_+-]+)?")
TAB_SIZE = 8

# Tags whose body is literal text (like HTML raw-text elements). Their body is
# taken from an indented block (or a quoted inline string), so tag-looking
# lines such as ``NTG(__file__)`` stay text instead of becoming children.
RAW_TEXT_TAGS = {"code", "textarea", "script", "style"}


@dataclass
class Comment:
    raw: str
    line: int


@dataclass
class Params:
    raw: str
    line: int


@dataclass
class Tag:
    name: str
    attrs: str | None
    text: str | None
    children: list["Node"] = field(default_factory=list)
    line: int = 0
    lang: str | None = None


@dataclass
class FuncDef:
    name: str
    params: str
    children: list["Node"] = field(default_factory=list)
    line: int = 0


@dataclass
class WidgetCall:
    name: str
    attrs: str | None
    line: int = 0


@dataclass
class RawLine:
    text: str
    children: list["Node"] = field(default_factory=list)
    line: int = 0


Node = Tag | Comment | Params | FuncDef | WidgetCall | RawLine

FUNC_DEF_RE = re.compile(r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")
WIDGET_RE = re.compile(r"callFunc:([A-Za-z_][A-Za-z0-9_]*)")
PLUGIN_PARAMS_RE = re.compile(r"Plugin\s*:")


def _scan_parens(source: str, start: int):
    """Return (inner, end) for the balanced group starting at source[start] == '('."""
    depth = 0
    index = start
    total = len(source)
    while index < total:
        char = source[index]
        if char in ("'", '"'):
            if source[index:index + 3] == char * 3:
                end = source.find(char * 3, index + 3)
                if end == -1:
                    return None, None
                index = end + 3
                continue
            index += 1
            while index < total:
                if source[index] == "\\":
                    index += 2
                    continue
                if source[index] == char:
                    index += 1
                    break
                index += 1
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return source[start + 1:index], index + 1
        index += 1
    return None, None


def _paren_failure(source: str, start: int):
    """Explain why the group starting at ``source[start] == '('`` is unbalanced.

    Returns ``(reason, column)`` where ``column`` is 1-based. The reason is a
    short human description such as an unterminated string or a missing ')'.
    """
    depth = 0
    index = start
    total = len(source)
    while index < total:
        char = source[index]
        if char in ("'", '"'):
            quote_at = index
            if source[index:index + 3] == char * 3:
                end = source.find(char * 3, index + 3)
                if end == -1:
                    return (
                        f"unterminated triple-quoted string "
                        f"(missing closing {char * 3})",
                        quote_at + 1,
                    )
                index = end + 3
                continue
            index += 1
            closed = False
            while index < total:
                if source[index] == "\\":
                    index += 2
                    continue
                if source[index] == char:
                    index += 1
                    closed = True
                    break
                index += 1
            if not closed:
                return (
                    f"unterminated string (missing closing {char})",
                    quote_at + 1,
                )
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return ("malformed attribute group", start + 1)
        index += 1
    return ("unclosed '(' — missing ')'", start + 1)


def _raise_paren_error(source, start, context, path, line):
    reason, column = _paren_failure(source, start)
    raise NtgSyntaxError(
        f"{reason} in {context}", path=path, line=line, column=column
    )


def split_params(text: str) -> list[str]:
    """Split a parameter/argument list on top-level commas."""
    parts: list[str] = []
    current: list[str] = []
    depth = 0
    index = 0
    total = len(text)
    while index < total:
        char = text[index]
        if char in ("'", '"'):
            if text[index:index + 3] == char * 3:
                end = text.find(char * 3, index + 3)
                if end == -1:
                    current.append(text[index:])
                    index = total
                    continue
                current.append(text[index:end + 3])
                index = end + 3
                continue
            current.append(char)
            index += 1
            while index < total:
                current.append(text[index])
                if text[index] == "\\" and index + 1 < total:
                    current.append(text[index + 1])
                    index += 2
                    continue
                if text[index] == char:
                    index += 1
                    break
                index += 1
            continue
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append("".join(current))
            current = []
            index += 1
            continue
        current.append(char)
        index += 1
    if current:
        parts.append("".join(current))
    return parts


def parse_tag_line(source: str, path=None, line=None):
    """Parse one de-indented line into (name, lang, attrs, text, has_colon).

    Two equivalent shapes are accepted; the parenthesised group is copied
    verbatim into the generated call:

        name(attrs): text
        name:(attrs): text

    ``name`` may carry a language suffix such as ``code/py``. ``has_colon``
    is True when the line carries a ':' or ends with an attribute group.
    A bare word with neither returns None and is treated as text.
    """
    match = TAG_NAME_RE.match(source)
    if match is None:
        return None

    raw_name = match.group(0)
    name, _, lang = raw_name.partition("/")
    lang = lang or None
    position = match.end()

    # Shape 1: name(attrs)
    if position < len(source) and source[position] == "(":
        inner, end = _scan_parens(source, position)
        if inner is None:
            _raise_paren_error(source, position, "attribute list", path, line)
        return _tail(source, name, lang, inner, end, forced_colon=False)

    # Shape 2: name:(...)
    if position >= len(source) or source[position] != ":":
        return None

    position += 1
    if position < len(source) and source[position] == "(":
        inner, end = _scan_parens(source, position)
        if inner is None:
            _raise_paren_error(source, position, "attribute list", path, line)
        return _tail(source, name, lang, inner, end, forced_colon=True)

    # Shape 2 without attributes: the rest of the line is the text.
    return name, lang, None, source[position:], True


def _tail(source, name, lang, attrs, position, forced_colon):
    """Read the optional ': text' tail after an attribute group."""
    while position < len(source) and source[position] in " \t":
        position += 1
    if position < len(source) and source[position] == ":":
        return name, lang, attrs, source[position + 1:], True
    remainder = source[position:]
    if forced_colon:
        return name, lang, attrs, (remainder if remainder.strip() else ""), True
    if remainder.strip():
        return name, lang, attrs, remainder, True
    return name, lang, attrs, None, False


def parse_widget_line(source: str, path=None, line=None) -> WidgetCall | None:
    """Parse a ``callFunc:name(attrs)`` widget call line.

    A widget call is a leaf: it never carries text or children. The
    attribute group is copied verbatim and forwarded to the generated
    function call.
    """
    match = WIDGET_RE.match(source)
    if match is None:
        return None

    name = match.group(1)
    position = match.end()

    attrs = None
    if position < len(source) and source[position] == "(":
        inner, end = _scan_parens(source, position)
        if inner is None:
            _raise_paren_error(source, position, "widget call", path, line)
        attrs = inner
        position = end

    if source[position:].strip():
        raise NtgSyntaxError(
            "unexpected text after widget call", path=path, line=line
        )
    return WidgetCall(name=name, attrs=attrs, line=line or 0)


class Parser:
    def __init__(self, text: str, path=None):
        self.path = path
        self.lines = text.splitlines()

    def _open_group_start(self, source):
        """Index of the attribute/parameter '(' if it starts an open group."""
        match = FUNC_DEF_RE.match(source)
        if match is not None:
            return match.end() - 1
        for pattern in (TAG_NAME_RE, WIDGET_RE):
            match = pattern.match(source)
            if match is None:
                continue
            position = match.end()
            if position < len(source) and source[position] == "(":
                return position
            if (
                position + 1 < len(source)
                and source[position] == ":"
                and source[position + 1] == "("
            ):
                return position + 1
        return None

    def _join_continuations(self, stripped, index, total):
        """Join following lines while an attribute group stays open."""
        start = self._open_group_start(stripped)
        if start is None:
            return stripped, index + 1
        source = stripped
        cursor = index + 1
        while _scan_parens(source, start)[0] is None and cursor < total:
            source = source + "\n" + self.lines[cursor]
            cursor += 1
        return source, cursor

    def parse(self) -> list[Node]:
        root: list[Node] = []
        stack: list[tuple[int, list[Node]]] = [(0, root)]
        index = 0
        total = len(self.lines)
        params_info = self._find_params()

        while index < total:
            if params_info is not None and index == params_info[1]:
                root.append(params_info[0])
                index = params_info[2]
                continue

            raw = self.lines[index]
            if not raw.strip():
                index += 1
                continue

            expanded = raw.expandtabs(TAB_SIZE)
            indent = len(expanded) - len(expanded.lstrip(" "))
            stripped = expanded.lstrip(" ")
            line_number = index + 1

            if stripped.startswith("#"):
                self._attach_comment(
                    stack, indent, Comment(raw=raw, line=line_number)
                )
                index += 1
                continue

            stripped, next_index = self._join_continuations(
                stripped, index, total
            )

            if WIDGET_RE.match(stripped):
                node = parse_widget_line(
                    stripped, path=self.path, line=line_number
                )
                if node is None:
                    raise NtgSyntaxError(
                        "invalid widget name", path=self.path, line=line_number
                    )
                self._attach_tag(stack, indent, node)
                index = next_index
                continue

            funcdef = self._try_funcdef(stripped, indent, line_number)
            if funcdef is not None:
                self._attach_tag(stack, indent, funcdef)
                index = next_index
                continue

            if stripped.startswith("("):
                raise NtgSyntaxError(
                    "function parameters must be on the first line",
                    path=self.path,
                    line=line_number,
                )

            parsed = parse_tag_line(stripped, path=self.path, line=line_number)
            if parsed is None or keyword.iskeyword(parsed[0]) or (
                hasattr(keyword, "issoftkeyword")
                and keyword.issoftkeyword(parsed[0])
            ):
                self._attach_tag(
                    stack,
                    indent,
                    RawLine(text=stripped.rstrip(), children=[], line=line_number),
                )
                index = next_index
                continue

            name, lang, attrs, inline_text, has_colon = parsed
            cursor = next_index
            if not has_colon:
                node_text = None
            elif name in RAW_TEXT_TAGS and (
                inline_text is None or not inline_text.strip()
            ):
                node_text, cursor = self._read_raw_body(indent, cursor, total)
            elif inline_text is not None and inline_text.strip():
                node_text, cursor = self._parse_text(
                    inline_text, cursor, total, line_number
                )
            else:
                node_text = None

            node = Tag(
                name=name,
                attrs=attrs,
                text=node_text,
                children=[],
                line=line_number,
                lang=lang,
            )
            self._attach_tag(stack, indent, node)
            index = cursor

        return root

    def _find_params(self):
        """Detect a leading ``Plugin:(lang, ...)`` signature line."""
        total = len(self.lines)
        index = 0
        while index < total:
            line = self.lines[index]
            if not line.strip():
                index += 1
                continue
            expanded = line.expandtabs(TAB_SIZE)
            stripped = expanded.lstrip(" ")
            if stripped.startswith("#"):
                index += 1
                continue
            break
        else:
            return None

        match = PLUGIN_PARAMS_RE.match(stripped)
        if match is None:
            return None

        indent = len(expanded) - len(stripped)
        if indent != 0:
            raise NtgSyntaxError(
                "plugin parameters must start at column 0",
                path=self.path,
                line=index + 1,
            )

        rest = stripped[match.end():].lstrip()
        if not rest.startswith("("):
            if rest.strip():
                raise NtgSyntaxError(
                    "expected '(' after 'Plugin:'",
                    path=self.path,
                    line=index + 1,
                )
            return Params(raw="", line=index + 1), index, index + 1

        start = index
        end = start + 1
        inner = None
        offset = 0
        source = ""
        while end <= total:
            source = "\n".join(self.lines[start:end])
            paren = source.find("(")
            if source[:paren].strip() != "Plugin:":
                raise NtgSyntaxError(
                    "expected 'Plugin:(' at the start of the file",
                    path=self.path,
                    line=start + 1,
                )
            inner, offset = _scan_parens(source, paren)
            if inner is not None:
                break
            end += 1

        if inner is None:
            _raise_paren_error(
                source, paren, "plugin parameters", self.path, start + 1
            )

        if source[offset:].strip():
            raise NtgSyntaxError(
                "unexpected text after plugin parameters",
                path=self.path,
                line=start + 1,
            )

        try:
            ast.parse(f"async def __ntg__({inner}): pass")
        except SyntaxError as exc:
            raise NtgSyntaxError(
                f"invalid plugin parameters: {exc.msg}",
                path=self.path,
                line=start + 1,
            )

        return Params(raw=inner.strip(), line=start + 1), start, end

    def _try_funcdef(self, stripped, indent, line_number):
        """Detect a ``def name(params):`` widget definition line."""
        match = FUNC_DEF_RE.match(stripped)
        if match is None:
            return None
        if indent != 0:
            raise NtgSyntaxError(
                "function definitions must start at column 0",
                path=self.path,
                line=line_number,
            )
        inner, end = _scan_parens(stripped, match.end() - 1)
        if inner is None:
            _raise_paren_error(
                stripped, match.end() - 1, "function definition",
                self.path, line_number,
            )
        tail = stripped[end:].strip()
        if not tail.startswith(":"):
            raise NtgSyntaxError(
                "expected ':' after function definition",
                path=self.path,
                line=line_number,
            )
        return FuncDef(
            name=match.group(1),
            params=inner.strip(),
            children=[],
            line=line_number,
        )

    def _parse_text(self, inline_text, cursor, total, line_number):
        """Resolve tag text from the ':' tail.

        A leading quote introduces a Python string literal: single/double
        quotes are one line, triple quotes may span lines (dedented). Any
        other tail is literal single-line text. Bare text never continues
        onto following lines.
        """
        stripped = inline_text.strip()
        if stripped.startswith('"""') or stripped.startswith("'''"):
            joined = inline_text
            while True:
                try:
                    value = ast.literal_eval(joined.strip())
                except SyntaxError:
                    if cursor >= total:
                        raise NtgSyntaxError(
                            "unclosed triple-quoted text",
                            path=self.path,
                            line=line_number,
                        )
                    joined = joined + "\n" + self.lines[cursor]
                    cursor += 1
                    continue
                break
            if not isinstance(value, str):
                raise NtgSyntaxError(
                    "tag text must be a string", path=self.path, line=line_number
                )
            return textwrap.dedent(value).strip("\n"), cursor

        if stripped[:1] in ('"', "'"):
            try:
                value = ast.literal_eval(stripped)
            except (SyntaxError, ValueError):
                raise NtgSyntaxError(
                    "invalid quoted tag text", path=self.path, line=line_number
                )
            if not isinstance(value, str):
                raise NtgSyntaxError(
                    "tag text must be a string", path=self.path, line=line_number
                )
            return value, cursor

        return stripped, cursor

    def _read_raw_body(self, indent, cursor, total):
        """Indented literal body for raw-text tags such as ``code``."""
        first = self._next_nonblank(cursor, total)
        if first is None or self._indent_of(self.lines[first]) <= indent:
            return None, cursor

        raw_lines = []
        while cursor < total:
            line = self.lines[cursor]
            if not line.strip():
                raw_lines.append("")
                cursor += 1
                continue
            if self._indent_of(line) <= indent:
                break
            raw_lines.append(line)
            cursor += 1
        while raw_lines and raw_lines[-1] == "":
            raw_lines.pop()
        indents = [self._indent_of(line) for line in raw_lines if line.strip()]
        dedent = min(indents) if indents else 0
        parts = []
        for line in raw_lines:
            if line == "":
                parts.append("")
            else:
                parts.append(line.expandtabs(TAB_SIZE)[dedent:].rstrip())
        text = "\n".join(parts)
        return (text if text.strip() else None), cursor

    def _next_nonblank(self, cursor, total):
        while cursor < total:
            if self.lines[cursor].strip():
                return cursor
            cursor += 1
        return None

    def _attach_tag(self, stack, indent, node):
        if indent > stack[-1][0]:
            parent_list = stack[-1][1]
            parent = parent_list[-1] if parent_list else None
            if not isinstance(parent, (Tag, FuncDef, RawLine)):
                raise NtgSyntaxError(
                    "unexpected indent", path=self.path, line=node.line
                )
            stack.append((indent, parent.children))
        else:
            while indent < stack[-1][0]:
                stack.pop()
            if indent != stack[-1][0]:
                raise NtgSyntaxError(
                    "unindent does not match any outer indentation level",
                    path=self.path,
                    line=node.line,
                )
        stack[-1][1].append(node)

    def _attach_comment(self, stack, indent, node):
        if indent > stack[-1][0]:
            parent_list = stack[-1][1]
            parent = parent_list[-1] if parent_list else None
            if isinstance(parent, (Tag, FuncDef, RawLine)):
                parent.children.append(node)
                return
            stack[-1][1].append(node)
            return
        if indent == stack[-1][0]:
            stack[-1][1].append(node)
            return
        for level_indent, children in reversed(stack):
            if level_indent <= indent:
                children.append(node)
                return
        stack[0][1].append(node)

    @staticmethod
    def _indent_of(line):
        expanded = line.expandtabs(TAB_SIZE)
        return len(expanded) - len(expanded.lstrip(" "))


def parse(text: str, path=None) -> list[Node]:
    return Parser(text, path=path).parse()
