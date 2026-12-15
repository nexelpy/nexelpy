"""Resolve the scan root and the CSS output path."""

import os
from pathlib import Path

from .settings import DEFAULT_OUTPUT_NAME


def coerce_path(value) -> Path:
    """Accept ``str``, ``Path`` or any path-like object (e.g. ``Pathing``)."""
    if isinstance(value, Path):
        return value
    try:
        return Path(os.fspath(value))
    except TypeError:
        return Path(str(value))


def resolve_root(file) -> Path:
    """Scan root: the directory of ``file`` (no ``.nexelpy`` dependency).

    QuickDesign only ever looks downward from the file that calls it, so a
    nested QuickDesign run in a subdirectory can own its own subtree.
    """
    return Path(file).resolve().parent


def resolve_output(file, export_path) -> Path:
    """Output file: custom path if given, else ``quickdesign.css`` next to file."""
    if export_path is None:
        return Path(file).resolve().parent / DEFAULT_OUTPUT_NAME
    return coerce_path(export_path)
