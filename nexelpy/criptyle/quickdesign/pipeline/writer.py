"""Write the generated rules to a CSS file."""

from pathlib import Path

from ..settings import HEADER


def write_css(rules, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(HEADER + "\n".join(rules) + "\n", encoding="utf-8")
    return path
