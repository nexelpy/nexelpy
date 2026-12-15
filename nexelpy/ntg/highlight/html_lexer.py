from __future__ import annotations

import re

from .tokens import Token

TAG_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9:_-]*")
ATTR_NAME_RE = re.compile(r"[^\s=>/]+")
ENTITY_RE = re.compile(r"&[A-Za-z][A-Za-z0-9]*;|&#[0-9]+;|&#x[0-9A-Fa-f]+;")


def _token(kind, text, start, end):
    return Token(kind=kind, text=text, start=start, end=end)


def _scan_quoted(code, index):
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


def tokenize_html(code):
    """Tokenize HTML/XML/SVG into tag, attribute and text tokens.

    Comments, doctype declarations, tag names, attribute names and
    quoted/unquoted values each get their own kind. Text between tags is
    emitted as ``text`` tokens so its colour can be themed.
    """
    tokens: list[Token] = []
    index = 0
    total = len(code)
    while index < total:
        char = code[index]

        if code.startswith("<!--", index):
            end = code.find("-->", index + 4)
            end = total if end == -1 else end + 3
            tokens.append(_token("comment", code[index:end], index, end))
            index = end
            continue

        if code.startswith("<!", index):
            end = code.find(">", index + 2)
            end = total if end == -1 else end + 1
            tokens.append(_token("doctype", code[index:end], index, end))
            index = end
            continue

        if char == "<" and index + 1 < total and (
            code[index + 1].isalpha() or code[index + 1] in "/?!"
        ):
            index = _scan_tag(code, index, tokens)
            continue

        if char == "&":
            match = ENTITY_RE.match(code, index)
            if match:
                tokens.append(
                    _token("entity", match.group(0), index, match.end())
                )
                index = match.end()
                continue

        end = index
        while end < total:
            if code.endswith("<!--", end) or code.startswith("<!", end):
                break
            if code[end] == "&" and ENTITY_RE.match(code, end):
                break
            if code[end] == "<" and end + 1 < total and (
                code[end + 1].isalpha() or code[end + 1] in "/?!"
            ):
                break
            end += 1
        text = code[index:end]
        if text.strip():
            tokens.append(_token("text", text, index, end))
        index = end if end > index else index + 1
    return tokens


def _scan_tag(code, index, tokens):
    total = len(code)
    start = index
    tokens.append(_token("punct", "<", start, start + 1))
    index += 1

    if index < total and code[index] == "/":
        tokens.append(_token("punct", "/", index, index + 1))
        index += 1

    match = TAG_NAME_RE.match(code, index)
    if match:
        tokens.append(_token("tag", match.group(0), match.start(), match.end()))
        index = match.end()

    while index < total:
        char = code[index]
        if char in " \t\r\n":
            index += 1
            continue
        if char == ">":
            tokens.append(_token("punct", ">", index, index + 1))
            return index + 1
        if char == "/" and index + 1 < total and code[index + 1] == ">":
            tokens.append(_token("punct", "/", index, index + 1))
            tokens.append(_token("punct", ">", index + 1, index + 2))
            return index + 2

        name_match = ATTR_NAME_RE.match(code, index)
        if name_match is None:
            index += 1
            continue
        tokens.append(
            _token("name", name_match.group(0), name_match.start(), name_match.end())
        )
        index = name_match.end()

        cursor = index
        while cursor < total and code[cursor] in " \t\r\n":
            cursor += 1
        if cursor < total and code[cursor] == "=":
            tokens.append(_token("op", "=", cursor, cursor + 1))
            cursor += 1
            while cursor < total and code[cursor] in " \t\r\n":
                cursor += 1
            if cursor < total and code[cursor] in "\"'":
                end = _scan_quoted(code, cursor)
                tokens.append(_token("str", code[cursor:end], cursor, end))
                index = end
            else:
                value_match = re.match(r"[^\s>]+", code[cursor:])
                if value_match:
                    end = cursor + value_match.end()
                    tokens.append(_token("str", code[cursor:end], cursor, end))
                    index = end
                else:
                    index = cursor
            continue
        index = cursor

    return index
