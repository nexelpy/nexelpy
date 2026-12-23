from __future__ import annotations

import ast
import os
from pathlib import Path

from .api import build_source
from .css import build_css, css_path_for, parse_colors, relative_href, write_css
from .errors import NtgError
from .log import log_error, log_summary
from .search import write_search_index

DEFAULT_IGNORE = {
    ".git",
    ".hg",
    ".svn",
    ".idea",
    ".vscode",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "env",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
}


def _calls_ntg(py_file: Path) -> bool:
    """True if ``py_file`` contains an ``NTG(...)`` call (AST, not text)."""
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8-sig"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id == "NTG":
            return True
        if isinstance(func, ast.Attribute) and func.attr == "NTG":
            return True
    return False


class NTG:
    """Compile every ``.ntg`` file under the calling file's directory.

    Usage::

        from ntg import NTG
        from nexelpy import Run

        @Run("before")
        def build_ntg():
            NTG(__file__)

    Scanning starts at the directory of ``file`` and walks its
    subdirectories only. If a subdirectory contains a Python file that calls
    ``NTG(...)``, that whole subdirectory is left untouched (its own NTG
    instance owns it). The shared ``ntg.css`` is written next to ``file``.
    Each ``<name>.ntg`` is compiled to ``<name>.py`` right beside it.
    """

    def __init__(
        self,
        file,
        ignore_dirs=None,
        strict=False,
        verbose=True,
        colors=None,
    ):
        self.file = Path(file).resolve()
        self.dir = self.file.parent
        self.root = self.dir
        self.ignore_dirs = set(DEFAULT_IGNORE) | set(ignore_dirs or ())
        self.strict = strict
        self.verbose = verbose
        self.colors = colors
        self.built: list[Path] = []
        self.unchanged: list[Path] = []
        self.errors: list[tuple[Path, Exception]] = []
        self.build()

    def _nested_ntg_dirs(self) -> set[Path]:
        """Directories (below ``self.dir``) that own their own NTG call."""
        nested: set[Path] = set()
        for dirpath, dirnames, filenames in os.walk(self.dir):
            current = Path(dirpath)
            dirnames[:] = [d for d in dirnames if d not in self.ignore_dirs]
            if current.resolve() == self.dir:
                continue
            for name in filenames:
                if name.endswith(".py") and _calls_ntg(current / name):
                    nested.add(current.resolve())
                    break
        return nested

    def iter_ntg_files(self):
        nested = self._nested_ntg_dirs()
        for dirpath, dirnames, filenames in os.walk(self.dir):
            current = Path(dirpath)
            dirnames[:] = sorted(
                d
                for d in dirnames
                if d not in self.ignore_dirs
                and (current / d).resolve() not in nested
            )
            for name in sorted(filenames):
                if name.endswith(".ntg"):
                    yield current / name

    def compile(self, path: Path, css_path: Path | None = None) -> Path | None:
        """Compile one ``.ntg`` file and return the written ``.py`` path."""
        text = path.read_text(encoding="utf-8-sig")
        css_href = None
        if css_path is not None:
            css_href = relative_href(path.with_suffix(".py"), css_path)
        search_entries: list[dict] = []
        generated = build_source(
            text,
            path=path,
            colors=self.colors,
            css_href=css_href,
            write_css_file=False,
            search_entries=search_entries,
        )
        if search_entries:
            self._search_entries.extend(search_entries)
        target = path.with_suffix(".py")
        try:
            current = target.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            current = None
        if current != generated:
            target.write_text(generated, encoding="utf-8")
            return target
        return None

    def build(self):
        _, class_colors = parse_colors(self.colors)
        write_css(self.file, build_css(class_colors))
        css_path = css_path_for(self.file)
        self._search_entries: list[dict] = []

        for path in self.iter_ntg_files():
            try:
                written = self.compile(path, css_path=css_path)
            except NtgError as error:
                self.errors.append((path, error))
                if self.verbose:
                    log_error(path, error)
                continue
            except OSError as error:
                self.errors.append((path, error))
                if self.verbose:
                    log_error(path, error)
                continue
            if written is not None:
                self.built.append(written)
            else:
                self.unchanged.append(path.with_suffix(".py"))
        write_search_index(self.file, self._search_entries)
        if self.verbose:
            log_summary(
                total=len(self.built) + len(self.unchanged) + len(self.errors),
                built=len(self.built),
                unchanged=len(self.unchanged),
                errors=len(self.errors),
            )
        if self.strict and self.errors:
            raise self.errors[0][1]
        return self

    @property
    def results(self):
        return {
            "root": self.root,
            "built": list(self.built),
            "unchanged": list(self.unchanged),
            "errors": list(self.errors),
        }

    def __repr__(self) -> str:
        return (
            f"NTG(root={self.root!r}, built={len(self.built)}, "
            f"unchanged={len(self.unchanged)}, errors={len(self.errors)})"
        )
