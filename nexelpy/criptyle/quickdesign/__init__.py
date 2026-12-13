"""QuickDesign: a Tailwind-style utility CSS generator for NexelPy.

The public entry point is the :class:`Quickdesign` class.
"""

from .quickdesign import QuickDesign, Quickdesign

__all__ = ["QuickDesign", "Quickdesign"]


def build_css(*args, **kwargs):
    """Legacy helper (kept for backward compatibility)."""
    from .generator import build_css as _build_css

    return _build_css(*args, **kwargs)
