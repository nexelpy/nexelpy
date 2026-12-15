from __future__ import annotations

import re

from .tokens import Token

IDENT_RE = re.compile(r"-?[A-Za-z_][A-Za-z0-9_-]*")
NUM_RE = re.compile(r"[0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]+)?(?:%|[A-Za-z]+)?")
HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
SELECTOR_PUNCT = ".#*[]"
COMBINATORS = ">+~"


def _token(kind, text, start, end):
    return Token(kind=kind, text=text, start=start, end=end)


def _scan_string(code, index):
    quote = code[index]
    cursor = index + 1
    total = len(code)
    while cursor < total:
        if code[cursor] == "\\":
            cursor += 2
            continue
        if code[cursor] == quote:
            return cursor + 1
        cursor += 1
    return total


def tokenize_css(code):
    """Tokenize CSS into selectors, properties, values and punctuation."""
    tokens: list[Token] = []
    index = 0
    total = len(code)
    depth = 0
    expect_property = False
    in_value = False

    while index < total:
        char = code[index]

        if char in " \t\r\n":
            index += 1
            continue

        if code.startswith("/*", index):
            end = code.find("*/", index + 2)
            end = total if end == -1 else end + 2
            tokens.append(_token("comment", code[index:end], index, end))
            index = end
            continue

        if char in "\"'":
            end = _scan_string(code, index)
            tokens.append(_token("str", code[index:end], index, end))
            index = end
            continue

        if char == "@" and depth == 0:
            match = IDENT_RE.match(code, index + 1)
            if match:
                tokens.append(_token("kw", code[index:match.end()], index, match.end()))
                index = match.end()
                continue

        if char == "{":
            tokens.append(_token("punct", "{", index, index + 1))
            depth += 1
            expect_property = True
            in_value = False
            index += 1
            continue
        if char == "}":
            tokens.append(_token("punct", "}", index, index + 1))
            depth = max(0, depth - 1)
            expect_property = True
            in_value = False
            index += 1
            continue
        if char == ";":
            tokens.append(_token("punct", ";", index, index + 1))
            expect_property = True
            in_value = False
            index += 1
            continue
        if char == ":":
            tokens.append(_token("punct", ":", index, index + 1))
            in_value = True
            index += 1
            continue

        if char.isdigit() or (char == "." and index + 1 < total and code[index + 1].isdigit()):
            match = NUM_RE.match(code, index)
            if match:
                tokens.append(_token("num", match.group(0), index, match.end()))
                index = match.end()
                continue

        if depth == 0:
            match = IDENT_RE.match(code, index)
            if match:
                tokens.append(_token("selector", match.group(0), index, match.end()))
                index = match.end()
                continue
            if char in SELECTOR_PUNCT:
                tokens.append(_token("punct", char, index, index + 1))
                index += 1
                continue
            if char in COMBINATORS:
                tokens.append(_token("op", char, index, index + 1))
                index += 1
                continue
            tokens.append(_token("punct", char, index, index + 1))
            index += 1
            continue

        if expect_property and not in_value:
            match = IDENT_RE.match(code, index)
            if match:
                tokens.append(_token("property", match.group(0), index, match.end()))
                index = match.end()
                expect_property = False
                continue
            if char in SELECTOR_PUNCT:
                tokens.append(_token("punct", char, index, index + 1))
                index += 1
                continue
            if char in COMBINATORS:
                tokens.append(_token("op", char, index, index + 1))
                index += 1
                continue
            tokens.append(_token("punct", char, index, index + 1))
            index += 1
            continue

        if char == "#":
            match = HEX_RE.match(code, index)
            if match:
                tokens.append(_token("num", match.group(0), index, match.end()))
                index = match.end()
                continue

        if code.startswith("!important", index):
            tokens.append(_token("kw", "!important", index, index + 10))
            index += 10
            continue

        match = IDENT_RE.match(code, index)
        if match:
            tokens.append(_token("name", match.group(0), index, match.end()))
            index = match.end()
            continue

        if char in "(),":
            tokens.append(_token("punct", char, index, index + 1))
            index += 1
            continue
        if char in "+-*/=<>!":
            tokens.append(_token("op", char, index, index + 1))
            index += 1
            continue

        tokens.append(_token("punct", char, index, index + 1))
        index += 1

    return tokens
