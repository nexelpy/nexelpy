from __future__ import annotations

import re

from .tokens import Token

IDENT_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
NUM_RE = re.compile(
    r"0[xX][0-9A-Fa-f]+|0[bB][01]+|0[oO][0-7]+|"
    r"[0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]+)?"
)

STORAGE = {
    "function", "class", "const", "let", "var", "import", "export",
    "from", "async", "await", "yield",
}
CONSTANTS = {"true", "false", "null", "undefined", "this", "super"}
KEYWORDS = {
    "return", "if", "else", "for", "while", "do", "switch", "case",
    "break", "continue", "new", "extends", "as", "try", "catch", "finally",
    "throw", "typeof", "instanceof", "in", "of", "delete", "void", "static",
    "get", "set", "default", "with", "debugger",
}
BUILTINS = {
    "console", "document", "window", "Math", "JSON", "Promise", "Array",
    "Object", "String", "Number", "Boolean", "Date", "RegExp", "Error",
    "Map", "Set", "Symbol", "parseInt", "parseFloat", "isNaN", "globalThis",
}

OPERATORS = [
    ">>>=", "===", "!==", "**=", "<<=", ">>=", "...", ">>>", "=>", "==",
    "!=", "<=", ">=", "&&", "||", "??", "++", "--", "+=", "-=", "*=", "/=",
    "%=", "&=", "|=", "^=", "<<", ">>", "**", "?.",
]
PUNCT = set("(){}[];,.")
OP_CHARS = set("+-*/%=<>!&|^~?:")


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


def _match_operator(code, index):
    for operator in OPERATORS:
        if code.startswith(operator, index):
            return operator
    if code[index] in OP_CHARS:
        return code[index]
    return None


def tokenize_js(code):
    """Tokenize JavaScript into keywords, strings, numbers and punctuation."""
    tokens: list[Token] = []
    index = 0
    total = len(code)

    while index < total:
        char = code[index]

        if char in " \t\r\n":
            index += 1
            continue

        if code.startswith("//", index):
            end = code.find("\n", index)
            end = total if end == -1 else end
            tokens.append(_token("comment", code[index:end], index, end))
            index = end
            continue
        if code.startswith("/*", index):
            end = code.find("*/", index + 2)
            end = total if end == -1 else end + 2
            tokens.append(_token("comment", code[index:end], index, end))
            index = end
            continue

        if char in "\"'`":
            end = _scan_string(code, index)
            tokens.append(_token("str", code[index:end], index, end))
            index = end
            continue

        if char.isdigit() or (char == "." and index + 1 < total and code[index + 1].isdigit()):
            match = NUM_RE.match(code, index)
            if match:
                tokens.append(_token("num", match.group(0), index, match.end()))
                index = match.end()
                continue

        match = IDENT_RE.match(code, index)
        if match:
            word = match.group(0)
            end = match.end()
            attr_context = (
                tokens
                and tokens[-1].kind == "punct"
                and tokens[-1].text == "."
                and tokens[-1].end == index
            )
            prev = tokens[-1] if tokens else None
            if (
                prev is not None
                and prev.kind == "storage"
                and prev.text in ("function", "class")
            ):
                kind = "def" if prev.text == "function" else "class"
            elif word in STORAGE:
                kind = "storage"
            elif word in CONSTANTS:
                kind = "const"
            elif word in KEYWORDS:
                kind = "kw"
            elif word in BUILTINS:
                kind = "builtin"
            elif attr_context:
                kind = "attr"
            else:
                look = end
                while look < total and code[look] in " \t\r\n":
                    look += 1
                kind = "call" if look < total and code[look] == "(" else "name"
            tokens.append(_token(kind, word, index, end))
            index = end
            continue

        operator = _match_operator(code, index)
        if operator is not None:
            kind = "punct" if operator in PUNCT else "op"
            tokens.append(_token(kind, operator, index, index + len(operator)))
            index += len(operator)
            continue

        if char in PUNCT:
            tokens.append(_token("punct", char, index, index + 1))
            index += 1
            continue

        tokens.append(_token("punct", char, index, index + 1))
        index += 1

    return tokens
