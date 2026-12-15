from __future__ import annotations

import re

from .tokens import Token

_PATTERNS = (
    ("comment", re.compile(r"(?://|#)[^\n]*")),
    ("str", re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`')),
    ("num", re.compile(r"\b(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\b")),
    ("name", re.compile(r"[A-Za-z_][A-Za-z0-9_]*")),
    ("op", re.compile(r"[+\-*/%=<>!&|^~]+")),
    ("punct", re.compile(r"[()\[\]{},.:;]")),
)


def tokenize_generic(code):
    tokens = []
    index = 0
    length = len(code)
    while index < length:
        if code[index].isspace():
            index += 1
            continue
        for kind, pattern in _PATTERNS:
            match = pattern.match(code, index)
            if match:
                tokens.append(
                    Token(
                        kind=kind,
                        text=match.group(0),
                        start=index,
                        end=match.end(),
                    )
                )
                index = match.end()
                break
        else:
            index += 1
    return tokens
