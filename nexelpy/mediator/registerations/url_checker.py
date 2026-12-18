from typing import Any, Tuple


class UrlChecker:
    @staticmethod
    def _normalize_prefixes(prefix: Any) -> Tuple[bool, list[str] | str]:
        if prefix is None:
            return True, []

        if isinstance(prefix, str):
            return True, [prefix] if prefix else []

        if isinstance(prefix, (list, tuple)):
            parts: list[str] = []
            for part in prefix:
                if not isinstance(part, str):
                    return False, "prefix items must be strings"
                if part == "":
                    continue
                parts.append(part)
            return True, parts

        return False, "prefix must be a string or a list of strings"

    @staticmethod
    def normalize_prefix(prefix: Any) -> str:
        ok, parts = UrlChecker._normalize_prefixes(prefix)
        if not ok:
            return ""
        return "".join(parts)

    @staticmethod
    def check(route: Any, prefix: Any) -> Tuple[bool, str]:
        if route is None:
            route = ""

        if not isinstance(route, str):
            return False, "route must be a string"

        ok, prefixes = UrlChecker._normalize_prefixes(prefix)
        if not ok:
            return False, prefixes

        if route and not route.startswith("/"):
            return False, "route must start with '/'"

        for part in prefixes:
            if not part.startswith("/"):
                return False, "prefix must start with '/'"

            if part.endswith("/"):
                return False, "prefix must not end with '/'"

        full_path = "".join(prefixes) + route

        if "//" in full_path:
            return False, "double slash detected in final url"

        return True, full_path
