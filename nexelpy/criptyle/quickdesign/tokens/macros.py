"""Compile-time ``@@name`` macros.

A macro is a named bundle of classes, e.g. ``{"@@btn": "bg=red-4 text=red-20"}``.
In the page you write ``Class="@@btn"``; QuickDesign emits one class,
``.@@btn { ... }``, built from every token in the macro value.
"""


class MacroTable:
    def __init__(self, mapping=None):
        self._values = {
            str(key): str(value) for key, value in (mapping or {}).items()
        }

    def __contains__(self, token: str) -> bool:
        return token in self._values

    def is_macro_token(self, token: str) -> bool:
        return token.startswith("@@") and token in self._values

    def value(self, token: str) -> str:
        return self._values[token]

    def names(self):
        return tuple(self._values)
