"""Compile-time ``@name`` variable substitution.

Variables are plain text replaced inside a class value, e.g.
``text=@color1`` -> ``text=#fff``. A single ``@`` is a variable; ``@@`` is a
macro token and is left untouched.
"""

import re

from ..settings import MAX_EXPANSION_DEPTH

# A single ``@`` not preceded by another ``@``, followed by a name.
_VAR_RE = re.compile(r"(?<!@)@([A-Za-z_][A-Za-z0-9_-]*)")


class VariableTable:
    def __init__(self, mapping=None):
        self._values = {}
        for key, val in (mapping or {}).items():
            name = str(key)
            if name.startswith("@"):
                name = name[1:]
            self._values[name] = str(val)

    def __contains__(self, name: str) -> bool:
        return name in self._values

    def get(self, name: str, default=None):
        return self._values.get(name, default)

    def substitute(self, text: str, _depth: int = 0) -> str:
        """Replace every ``@name`` in ``text`` with its value (recursively)."""
        if _depth > MAX_EXPANSION_DEPTH:
            return text

        def replace(match: re.Match) -> str:
            name = match.group(1)
            if name not in self._values:
                return match.group(0)
            return self.substitute(self._values[name], _depth + 1)

        return _VAR_RE.sub(replace, text)

    def substitute_token(self, token: str) -> str:
        """Substitute variables only in the value part (after ``=``)."""
        if "=" not in token:
            return token
        head, value = token.split("=", 1)
        return head + "=" + self.substitute(value)
