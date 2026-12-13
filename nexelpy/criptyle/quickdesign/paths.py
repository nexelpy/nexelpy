"""Resolve the project root and the CSS output path."""

import os
from pathlib import Path

from .scanner import find_root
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
    """Project root: nearest ``.nexelpy`` marker, else the file's directory."""
    path = Path(file).resolve()
    return find_root(path) or path.parent


def resolve_output(file, export_path) -> Path:
    """Output file: custom path if given, else ``quickdesign.css`` next to file."""
    if export_path is None:
        return Path(file).resolve().parent / DEFAULT_OUTPUT_NAME
    return coerce_path(export_path)
