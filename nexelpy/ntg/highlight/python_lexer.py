from __future__ import annotations

import ast
import builtins
import io
import keyword
import logging
import tokenize

from .tokens import Token

LOGGER = logging.getLogger("ntg.highlight.python")

BUILTIN_NAMES = frozenset(dir(builtins))
PUNCTUATION = frozenset("()[]{},.:;")
FSTRING_TYPES = {
    getattr(tokenize, name)
    for name in ("FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END")
    if hasattr(tokenize, name)
}


def _line_offsets(code):
    lines = code.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    return offsets


def _abs(offsets, row, col):
    if row <= 0:
        return 0
    if row - 1 >= len(offsets):
        return offsets[-1]
    return offsets[row - 1] + col


def _lexical_kind(tok):
    if tok.type == tokenize.COMMENT:
        return "comment"
    if tok.type == tokenize.STRING or tok.type in FSTRING_TYPES:
        return "str"
    if tok.type == tokenize.NUMBER:
        return "num"
    if tok.type == tokenize.NAME:
        if keyword.iskeyword(tok.string):
            if tok.string in ("def", "class"):
                return "storage"
            return "kw"
        if tok.string in BUILTIN_NAMES:
            return "builtin"
        if len(tok.string) > 4 and tok.string.startswith("__") and tok.string.endswith("__"):
            return "builtin"
        return "name"
    if tok.type == tokenize.OP:
        return "punct" if tok.string in PUNCTUATION else "op"
    if tok.type == tokenize.ERRORTOKEN:
        return "error"
    return None


def tokenize_python(code):
    """Return ``(tokens, error)``; ``tokens`` is None when lexing fails."""
    offsets = _line_offsets(code)
    tokens = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(code).readline):
            if tok.type in (
                tokenize.ENCODING,
                tokenize.ENDMARKER,
                tokenize.NEWLINE,
                tokenize.NL,
                tokenize.INDENT,
                tokenize.DEDENT,
            ):
                continue
            if not tok.string or (
                tok.type == tokenize.ERRORTOKEN and tok.string.isspace()
            ):
                continue
            kind = _lexical_kind(tok)
            if kind is None:
                continue
            tokens.append(
                Token(
                    kind=kind,
                    text=tok.string,
                    start=_abs(offsets, tok.start[0], tok.start[1]),
                    end=_abs(offsets, tok.end[0], tok.end[1]),
                    start_row=tok.start[0],
                    start_col=tok.start[1],
                    end_row=tok.end[0],
                    end_col=tok.end[1],
                )
            )
    except (tokenize.TokenError, IndentationError, SyntaxError) as exc:
        return None, str(exc)

    _enrich_with_ast(code, tokens, offsets)
    return tokens, None


def _node_span(node, offsets):
    if not hasattr(node, "lineno"):
        return None
    end_lineno = getattr(node, "end_lineno", None)
    end_col = getattr(node, "end_col_offset", None)
    if end_lineno is None or end_col is None:
        return None
    return _abs(offsets, node.lineno, node.col_offset), _abs(
        offsets, end_lineno, end_col
    )


def _mark_name(tokens, node, kind, priority, exact):
    for token in tokens:
        if (
            token.start_row == node.lineno
            and token.text == node.name
            and token.start_col >= node.col_offset
        ):
            exact[(token.start, token.end)] = (kind, priority)
            return


def _enrich_with_ast(code, tokens, offsets):
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        LOGGER.warning(
            "ntg: python AST parse failed (%s); using tokenize only", exc
        )
        return

    exact = {}
    contain = []

    def mark(node, kind, priority):
        span = _node_span(node, offsets)
        if span:
            exact[span] = (kind, priority)

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _mark_name(tokens, node, "def", 100, exact)
        elif isinstance(node, ast.ClassDef):
            _mark_name(tokens, node, "class", 100, exact)
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute):
                span = _node_span(func, offsets)
                if span:
                    exact[(span[1] - len(func.attr), span[1])] = ("call", 50)
            else:
                mark(func, "call", 50)
        elif isinstance(node, ast.arg):
            mark(node, "param", 60)
        elif isinstance(node, ast.Attribute):
            span = _node_span(node, offsets)
            if span:
                exact[(span[1] - len(node.attr), span[1])] = ("attr", 40)
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, (bool, type(None))):
                mark(node, "const", 20)

    for node in ast.walk(tree):
        for decorator in getattr(node, "decorator_list", []) or []:
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            span = _node_span(target, offsets)
            if span:
                contain.append((span[0], span[1], "decorator"))

    for token in tokens:
        role = exact.get((token.start, token.end))
        if role is not None:
            token.kind = role[0]
            continue
        if token.kind not in ("name", "attr", "call"):
            continue
        for start, end, kind in contain:
            if start <= token.start and token.end <= end:
                token.kind = kind
                break
