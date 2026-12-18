from typing import Any, Tuple


def normalize_sitemap(value: Any) -> Tuple[bool, bool | dict[str, str], str]:
    if value is False or value is None:
        return True, False, ""

    if value is True:
        return True, True, ""

    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not isinstance(item, str):
                return False, False, "sitemap dict keys and values must be strings"
        return True, dict(value), ""

    return False, False, "sitemap must be a bool or a dict of strings"
