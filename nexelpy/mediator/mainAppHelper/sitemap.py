from pathlib import Path
from typing import Any, Iterable
from xml.sax.saxutils import escape


SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"


def collect_sitemap_entries(routes: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for route in routes or []:
        sitemap = route.get("sitemap")
        if sitemap is False or sitemap is None:
            continue

        path = route.get("path")
        if not isinstance(path, str) or not path:
            continue

        meta = sitemap if isinstance(sitemap, dict) else {}
        entries.append({"path": path, "meta": meta})
    return entries


class SiteMap:
    def __init__(
        self,
        entries: list[dict[str, Any]],
        domain: str = "",
        output_file: str | Path | None = None,
    ):
        self.entries = entries
        self.domain = (domain or "").rstrip("/")
        self.output_file = Path(output_file) if output_file is not None else None

    def _loc(self, path: str) -> str:
        if not self.domain:
            return path
        if path == "/":
            return self.domain + "/"
        return self.domain + path

    def build(self) -> str:
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<urlset xmlns="{SITEMAP_NAMESPACE}">',
        ]

        for entry in self.entries:
            lines.append("  <url>")
            lines.append(f"    <loc>{escape(self._loc(entry['path']))}</loc>")
            for key, value in (entry.get("meta") or {}).items():
                lines.append(f"    <{key}>{escape(str(value))}</{key}>")
            lines.append("  </url>")

        lines.append("</urlset>")
        return "\n".join(lines) + "\n"

    def write(self) -> Path | None:
        if not self.entries or self.output_file is None:
            return None
        self.output_file.write_text(self.build(), encoding="utf-8")
        return self.output_file
