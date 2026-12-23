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
    kind: str = "widget"
    cache: bool = False


@dataclass
class SearchDirective:
    url: str
    line: int = 0
    id_base: str = ""
    id_start: int = 0


@dataclass
class SearchSpec:
    terms: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)


@dataclass
class Tag:
    name: str
    attrs: str | None
    text: str | None
    children: list["Node"] = field(default_factory=list)
    line: int = 0
    lang: str | None = None
    assign: str | None = None
    search: SearchSpec | None = None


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
class WidgetBlock:
    name: str
    attrs: str | None
    children: list["Node"] = field(default_factory=list)
    returns: list[str] = field(default_factory=list)
    line: int = 0


@dataclass
class ElementRef:
    name: str
    children: list["Node"] = field(default_factory=list)
    line: int = 0


@dataclass
class RawLine:
    text: str
    children: list["Node"] = field(default_factory=list)
    line: int = 0


Node = (
    Tag
    | Comment
    | Params
    | SearchDirective
    | FuncDef
    | WidgetCall
    | WidgetBlock
    | ElementRef
    | RawLine
)

FUNC_DEF_RE = re.compile(r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")
WIDGET_RE = re.compile(r"callFunc:([A-Za-z_][A-Za-z0-9_]*)")
HEADER_PARAMS_RE = re.compile(r"^(Plugin|Widget)\s*(?::|(?=\())")
ASSIGN_TAG_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", re.S)
ELEMENT_REF_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*$")
SEARCH_DIRECTIVE_RE = re.compile(
    r"^(?:search\s*:\s*(.+)|Search\s*\((.*)\))\s*$", re.S
)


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


def _read_search_group(source: str, position: int):
    """Read a ``{...}`` search spec at ``position`` when it parses cleanly."""
    if position >= len(source) or source[position] != "{":
        return None, position
    end = _search_spec_end(source[position:])
    if end is None:
        return None, position
    raw = source[position:position + end]
    if parse_search_spec(raw) is None:
        return None, position
    return raw, position + end


def parse_tag_line_full(source: str, path=None, line=None):
    """Parse one de-indented line into
    ``(name, lang, attrs, text, has_colon, search_raw)``.

    The parenthesised attribute group is copied verbatim into the generated
    call, and an optional ``{...}`` search spec may follow it before the
    colon::

        name(attrs){tags:"h2 h3", keyword:"one two"}: text
        name{tags:"*"}:
        name(attrs): text

    The legacy ``name:(attrs)`` shape is still accepted. ``name`` may carry a
    language suffix such as ``code/py``. A bare word with neither attributes
    nor a colon returns None and is treated as text.
    """
    match = TAG_NAME_RE.match(source)
    if match is None:
        return None

    raw_name = match.group(0)
    name, _, lang = raw_name.partition("/")
    lang = lang or None
    position = match.end()

    attrs = None
    search_raw = None
    forced_colon = False

    # Shape 1: name(attrs)
    if position < len(source) and source[position] == "(":
        inner, end = _scan_parens(source, position)
        if inner is None:
            _raise_paren_error(source, position, "attribute list", path, line)
        attrs = inner
        position = end
    # Legacy shape: name:(attrs)
    elif (
        position + 1 < len(source)
        and source[position] == ":"
        and source[position + 1] == "("
    ):
        inner, end = _scan_parens(source, position + 1)
        if inner is None:
            _raise_paren_error(
                source, position + 1, "attribute list", path, line
            )
        attrs = inner
        position = end
        forced_colon = True

    # Search spec: name(attrs){...} or name{...}
    while position < len(source) and source[position] in " \t":
        position += 1
    search_raw, position = _read_search_group(source, position)

    if attrs is None and search_raw is None and (
        position >= len(source) or source[position] != ":"
    ):
        return None

    # Optional ': text' tail
    while position < len(source) and source[position] in " \t":
        position += 1
    if position < len(source) and source[position] == ":":
        return (
            name,
            lang,
            attrs,
            source[position + 1:],
            True,
            search_raw,
        )
    remainder = source[position:]
    if forced_colon:
        return (
            name,
            lang,
            attrs,
            (remainder if remainder.strip() else ""),
            True,
            search_raw,
        )
    if remainder.strip():
        return name, lang, attrs, remainder, True, search_raw
    return name, lang, attrs, None, False, search_raw


def parse_tag_line(source: str, path=None, line=None):
    """Parse one de-indented line into (name, lang, attrs, text, has_colon)."""
    parsed = parse_tag_line_full(source, path=path, line=line)
    if parsed is None:
        return None
    return parsed[:5]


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


def _extract_return_names(body_lines: list[str]) -> list[str]:
    """Return variable names from ``return NAME`` / ``return A, B`` lines."""
    names: list[str] = []
    for line in body_lines:
        stripped = line.strip()
        if not stripped.startswith("return"):
            continue
        if len(stripped) > 6 and (stripped[6].isalnum() or stripped[6] == "_"):
            continue
        try:
            tree = ast.parse(f"def __ntg__():\n    {stripped}")
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Return) or node.value is None:
                continue
            value = node.value
            values = (
                value.elts
                if isinstance(value, (ast.Tuple, ast.List))
                else [value]
            )
            for item in values:
                if isinstance(item, ast.Name) and item.id not in names:
                    names.append(item.id)
    return names


def _search_value(value: str) -> str:
    value = value.strip()
    if value[:1] in ("'", '"'):
        try:
            parsed = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            return value.strip("'\"")
        if isinstance(parsed, str):
            return parsed.strip()
    return value


def _search_list(raw: str) -> list[str]:
    values: list[str] = []
    for part in split_params(raw):
        value = _search_value(part)
        if value:
            values.append(value)
    return values


def _search_tokens(value: str) -> list[str]:
    """Split a search value into tokens.

    A list literal keeps its comma-separated items; a string (or bare value)
    is split on whitespace: ``"h2 h3 p"`` -> ``["h2", "h3", "p"]``.
    """
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        return _search_list(value[1:-1])
    text = _search_value(value)
    return [part for part in text.split() if part]


def parse_search_spec(raw: str) -> SearchSpec | None:
    """Parse ``[term, term]`` or ``{keyword:"a b", tags:"h2 h3"}``."""
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        return SearchSpec(terms=_search_list(raw[1:-1]))
    if not (raw.startswith("{") and raw.endswith("}")):
        return None

    inner = raw[1:-1].strip()
    if not inner:
        return None

    spec = SearchSpec()
    found = False
    for part in split_params(inner):
        if ":" not in part:
            return None
        key, value = part.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if key in ("keywords", "keyword"):
            found = True
            spec.terms.extend(_search_tokens(value))
        elif key in ("tags", "tag"):
            found = True
            for tag in _search_tokens(value):
                if tag:
                    spec.tags.append("*" if tag == "*" else tag.lower())
        else:
            return None
    return spec if found else None


def _search_spec_end(source: str) -> int | None:
    """Return the end index of a leading ``[...]`` or ``{...}`` group."""
    if not source or source[0] not in "[{":
        return None
    pairs = {"(": ")", "[": "]", "{": "}"}
    stack: list[str] = []
    quote = None
    index = 0
    total = len(source)
    while index < total:
        char = source[index]
        if quote is not None:
            if char == "\\":
                index += 2
                continue
            if char == quote:
                quote = None
            index += 1
            continue
        if char in ("'", '"'):
            quote = char
            index += 1
            continue
        if char in pairs:
            stack.append(char)
        elif char in ")]}":
            if not stack or pairs[stack[-1]] != char:
                return None
            stack.pop()
            if not stack:
                return index + 1
        index += 1
    return None


class Parser:
    def __init__(self, text: str, path=None):
        self.path = path
        self.lines = text.splitlines()
        self.widget_names: set[str] = set()
        self.widget_returns: dict[str, list[str]] = {}
        self.element_names: set[str] = set()
        self._scan_widget_defs()

    def _scan_widget_defs(self):
        """Collect helper ``def`` names and their returned element names."""
        total = len(self.lines)
        for index, line in enumerate(self.lines):
            expanded = line.expandtabs(TAB_SIZE)
            if not expanded.strip() or expanded.startswith(" "):
                continue
            match = FUNC_DEF_RE.match(expanded)
            if match is None:
                continue
            name = match.group(1)
            self.widget_names.add(name)
            body: list[str] = []
            cursor = index + 1
            while cursor < total:
                nxt = self.lines[cursor]
                if not nxt.strip():
                    body.append(nxt)
                    cursor += 1
                    continue
                if self._indent_of(nxt) == 0:
                    break
                body.append(nxt)
                cursor += 1
            self.widget_returns[name] = _extract_return_names(body)
            self.element_names.update(self.widget_returns[name])

    def _open_group_start(self, source):
        """Index of the attribute/parameter '(' if it starts an open group."""
        assign = ASSIGN_TAG_RE.match(source)
        if assign is not None:
            rhs = assign.group(2)
            lead = len(rhs) - len(rhs.lstrip())
            inner = self._open_group_start(rhs.lstrip())
            return None if inner is None else assign.start(2) + lead + inner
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

    def _try_widget_call(self, stripped, line_number):
        """Parse ``helper(...)`` / ``helper(...):`` for a known ``def``."""
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*", stripped)
        if match is None:
            return None
        name = match.group(1)
        if name not in self.widget_names:
            return None

        position = match.end()
        if position >= len(stripped) or stripped[position] != "(":
            raise NtgSyntaxError(
                f"function call requires parentheses: use {name}()",
                path=self.path,
                line=line_number,
            )
        attrs = None
        inner, end = _scan_parens(stripped, position)
        if inner is None:
            _raise_paren_error(
                stripped, position, "widget call", self.path, line_number
            )
        attrs = inner
        position = end

        rest = stripped[position:].strip()
        if rest.startswith(":"):
            if rest[1:].strip():
                raise NtgSyntaxError(
                    "unexpected text after widget call",
                    path=self.path,
                    line=line_number,
                )
            return WidgetBlock(
                name=name,
                attrs=attrs,
                returns=list(self.widget_returns.get(name, [])),
                line=line_number,
            )
        if rest:
            raise NtgSyntaxError(
                "unexpected text after widget call",
                path=self.path,
                line=line_number,
            )
        return WidgetCall(name=name, attrs=attrs, line=line_number)

    def _parse_assignment_tag(self, stripped, line_number):
        """Parse ``NAME=tag(attrs)`` into tag fields plus the target name."""
        match = ASSIGN_TAG_RE.match(stripped)
        if match is None:
            return None
        target = match.group(1)
        rhs = match.group(2).strip()
        parsed = parse_tag_line_full(rhs, path=self.path, line=line_number)
        if parsed is None:
            return None
        return (target, *parsed)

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

            search_directive = self._try_search_directive(stripped, line_number)
            if search_directive is not None:
                self._attach_tag(stack, indent, search_directive)
                index = next_index
                continue

            widget_call = self._try_widget_call(stripped, line_number)
            if widget_call is not None:
                self._attach_tag(stack, indent, widget_call)
                index = next_index
                continue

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

            element_ref = ELEMENT_REF_RE.match(stripped)
            if element_ref is not None and element_ref.group(1) in self.element_names:
                self._attach_tag(
                    stack,
                    indent,
                    ElementRef(
                        name=element_ref.group(1),
                        children=[],
                        line=line_number,
                    ),
                )
                index = next_index
                continue

            if stripped.startswith("("):
                raise NtgSyntaxError(
                    "function parameters must be on the first line",
                    path=self.path,
                    line=line_number,
                )

            assigned_target = None
            parsed = self._parse_assignment_tag(stripped, line_number)
            if parsed is not None:
                assigned_target, *parsed_fields = parsed
                parsed = tuple(parsed_fields)
            else:
                parsed = parse_tag_line_full(
                    stripped, path=self.path, line=line_number
                )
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

            name, lang, attrs, inline_text, has_colon, search_raw = parsed
            search_spec = None
            if search_raw is not None:
                search_spec = parse_search_spec(search_raw)
            if search_spec is None and inline_text is not None:
                stripped_inline = inline_text.strip()
                spec_end = _search_spec_end(stripped_inline)
                if spec_end is not None:
                    search_spec = parse_search_spec(
                        stripped_inline[:spec_end]
                    )
                    if search_spec is not None:
                        remainder = stripped_inline[spec_end:].strip()
                        if remainder.startswith(":"):
                            inline_text = remainder[1:]
                        elif remainder:
                            inline_text = remainder
                        else:
                            inline_text = None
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
                assign=assigned_target,
                search=search_spec,
            )
            self._attach_tag(stack, indent, node)
            index = cursor

        return root

    def _try_search_directive(self, stripped, line_number):
        """Parse a top-level ``Search("/url")`` or ``search:"/url"`` declaration."""
        match = SEARCH_DIRECTIVE_RE.match(stripped)
        if match is None:
            return None
        value = (
            match.group(1) if match.group(1) is not None else match.group(2)
        ).strip()
        if value.startswith("(") and value.endswith(")"):
            value = value[1:-1].strip()
        if value[:1] in ("'", '"'):
            try:
                url = ast.literal_eval(value)
            except (SyntaxError, ValueError):
                raise NtgSyntaxError(
                    "invalid search URL literal",
                    path=self.path,
                    line=line_number,
                )
        else:
            url = value
        if not isinstance(url, str) or not url.strip():
            raise NtgSyntaxError(
                "search URL must be a non-empty string",
                path=self.path,
                line=line_number,
            )
        return SearchDirective(url=url.strip(), line=line_number)

    def _find_params(self):
        """Detect a leading optional ``@cache`` and ``Plugin(...)``/``Widget(...)`` header."""
        total = len(self.lines)

        def next_significant(start):
            i = start
            while i < total:
                line = self.lines[i]
                if not line.strip():
                    i += 1
                    continue
                expanded = line.expandtabs(TAB_SIZE)
                stripped = expanded.lstrip(" ")
                if stripped.startswith("#"):
                    i += 1
                    continue
                return i, expanded, stripped
            return None

        found = next_significant(0)
        if found is None:
            return None
        index, expanded, stripped = found
        first_index = index
        cache = False

        if re.fullmatch(r"@cache\s*(?:#.*)?", stripped):
            cache = True
            found = next_significant(index + 1)
            if found is None:
                return None
            index, expanded, stripped = found

        match = HEADER_PARAMS_RE.match(stripped)
        if match is None:
            return None

        kind = match.group(1).lower()
        label = match.group(1)
        indent = len(expanded) - len(stripped)
        if indent != 0:
            raise NtgSyntaxError(
                f"{kind} parameters must start at column 0",
                path=self.path,
                line=index + 1,
            )

        rest = stripped[match.end():].lstrip()
        if not rest.startswith("("):
            if rest.strip():
                raise NtgSyntaxError(
                    f"expected '(' after '{label}:'",
                    path=self.path,
                    line=index + 1,
                )
            return (
                Params(raw="", line=index + 1, kind=kind, cache=cache),
                first_index,
                index + 1,
            )

        start = index
        end = start + 1
        inner = None
        offset = 0
        source = ""
        while end <= total:
            source = "\n".join(self.lines[start:end])
            paren = source.find("(")
            if not re.fullmatch(r"(Plugin|Widget)\s*:?", source[:paren].strip()):
                raise NtgSyntaxError(
                    "expected 'Plugin:(' or 'Widget:(' at the start of the file",
                    path=self.path,
                    line=start + 1,
                )
            inner, offset = _scan_parens(source, paren)
            if inner is not None:
                break
            end += 1

        if inner is None:
            _raise_paren_error(
                source, paren, f"{kind} parameters", self.path, start + 1
            )

        if source[offset:].strip():
            raise NtgSyntaxError(
                f"unexpected text after {kind} parameters",
                path=self.path,
                line=start + 1,
            )

        if kind == "widget":
            signature_params = f"view, {inner}" if inner.strip() else "view"
        else:
            signature_params = inner
        try:
            compile(
                f"async def __ntg__({signature_params}): pass",
                "<ntg>",
                "exec",
            )
        except SyntaxError as exc:
            raise NtgSyntaxError(
                f"invalid {kind} parameters: {exc.msg}",
                path=self.path,
                line=start + 1,
            )

        return (
            Params(raw=inner.strip(), line=start + 1, kind=kind, cache=cache),
            first_index,
            end,
        )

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
            if not isinstance(
                parent, (Tag, FuncDef, RawLine, WidgetBlock, ElementRef)
            ):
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
            if isinstance(
                parent, (Tag, FuncDef, RawLine, WidgetBlock, ElementRef)
            ):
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
