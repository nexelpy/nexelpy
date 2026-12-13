"""Normalize the variables/macros inputs (a dict or a list of dicts)."""


def merge_tables(value, label: str = "table") -> dict:
    """Return one merged dict from ``None``, a dict, or a list of dicts.

    Later dicts override earlier ones, which makes it easy to layer a base
    theme and per-page overrides.
    """
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, (list, tuple)):
        merged = {}
        for index, item in enumerate(value):
            if not isinstance(item, dict):
                raise TypeError(
                    f"{label}[{index}] must be a dict, got "
                    f"{type(item).__name__}"
                )
            merged.update(item)
        return merged
    raise TypeError(
        f"{label} must be a dict or a list of dicts, got "
        f"{type(value).__name__}"
    )
