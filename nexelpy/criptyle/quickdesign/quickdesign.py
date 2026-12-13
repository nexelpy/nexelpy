"""The ``Quickdesign`` entry point.

Usage::

    from nexelpy import Quickdesign, Run

    @Run("before")
    def style():
        Quickdesign(__file__)

Macros and variables can be declared in any project file as::

    __QDmacro__ = {"@@btn": "bg=red-4 text=red-20"}
    __QDvar__ = {"@color1": "#fff"}
    __QEdark__ = {"surface": "slate-18"}

They are discovered automatically. Explicit constructor arguments are merged
last, so they override discovered values.

Signature: ``Quickdesign(file, export_path=None, macros=None, variables=None,
dark=None, ignore_dirs=None, preflight=True)``.
"""

from pathlib import Path

from .pipeline.renderer import render_tokens
from .pipeline.writer import write_css
from .inputs import merge_tables
from .paths import resolve_output, resolve_root
from .preflight import preflight_rules
from .scanner import scan_project_with_tables, scan_source
from .tokens.macros import MacroTable
from .tokens.variables import VariableTable


class QuickDesign:
    def __init__(
        self,
        file,
        export_path=None,
        macros=None,
        variables=None,
        dark=None,
        ignore_dirs=None,
        preflight=True,
    ):
        self.file = Path(file)
        self.root = resolve_root(self.file)
        self.output = resolve_output(self.file, export_path)
        self._explicit_macros = merge_tables(macros, "macros")
        self._explicit_variables = merge_tables(variables, "variables")
        self._explicit_dark = merge_tables(dark, "dark")
        self.ignore_dirs = ignore_dirs
        self.preflight = preflight
        self.tokens = []
        self.rules = []
        self.macros = MacroTable()
        self.variables = VariableTable()
        self.build()

    def build(self):
        """Scan the project, resolve tokens, and write the CSS file."""
        (
            tokens,
            found_macros,
            found_variables,
            found_dark,
        ) = scan_project_with_tables(self.root, self.ignore_dirs)
        # Always include the entry file itself. It can be outside the detected
        # root, live in an ignored folder, or be a symlink; AST parsing never
        # imports it, so this cannot trigger a reload.
        if self.file.is_file():
            try:
                source = self.file.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                source = None
        else:
            source = None
        if source is not None:
            entry_tokens, entry_macros, entry_variables, entry_dark = (
                scan_source(source, str(self.file))
            )
            seen = set(tokens)
            for token in entry_tokens:
                if token not in seen:
                    seen.add(token)
                    tokens.append(token)
            found_macros = merge_tables(
                [entry_macros, found_macros], "macros"
            )
            found_variables = merge_tables(
                [entry_variables, found_variables], "variables"
            )
            found_dark = merge_tables([entry_dark, found_dark], "dark")
        macros = merge_tables([found_macros, self._explicit_macros], "macros")
        variables = merge_tables(
            [found_variables, self._explicit_variables], "variables"
        )
        dark = merge_tables([found_dark, self._explicit_dark], "dark")
        self.macros = MacroTable(macros)
        self.variables = VariableTable(variables)
        self.dark = dark
        self.tokens = tokens
        self.rules = render_tokens(
            self.tokens, self.variables, self.macros, dark
        )
        if self.preflight:
            self.rules = preflight_rules() + self.rules
        write_css(self.rules, self.output)
        return self.output

    @property
    def css(self) -> str:
        """The generated CSS as a string (header included)."""
        from .settings import HEADER

        return HEADER + "\n".join(self.rules) + "\n"

    def __repr__(self) -> str:
        return (
            f"Quickdesign(file={self.file!r}, output={self.output!r}, "
            f"rules={len(self.rules)})"
        )


# Backwards-compatible alias: earlier releases exported ``Quickdesign``.
Quickdesign = QuickDesign
