"""Legacy helper kept for backward compatibility.

Prefer the ``Quickdesign`` class directly. This wrapper builds the project CSS
without needing a real ``__file__``.
"""

from pathlib import Path

from .quickdesign import Quickdesign


def build_css(output_path="static/css/quickdesign.css", root=None, ignore_dirs=None):
    """Scan ``root`` (or the cwd) and write one de-duplicated CSS file."""
    base = Path(root).resolve() if root is not None else Path.cwd()
    marker_file = base / "__quickdesign__.py"
    return Quickdesign(
        marker_file,
        export_path=base / output_path,
        ignore_dirs=ignore_dirs,
    ).output
