from __future__ import annotations

from pathlib import Path

from .codegen import function_name_for, generate, has_highlighted_code
from .css import build_css, css_path_for, parse_colors, relative_href, write_css
from .errors import NtgBuildError
from .parser import parse
from .search import collect_search_entries


def build_source(
    text: str,
    path=None,
    colors=None,
    css_href=None,
    write_css_file=True,
    search_entries=None,
) -> str:
    nodes = parse(text, path=path)
    if search_entries is not None and path is not None:
        search_entries.extend(collect_search_entries(nodes, path))
    function_name = function_name_for(path) if path is not None else "render"
    _, class_colors = parse_colors(colors)
    if has_highlighted_code(nodes):
        css_content = build_css(class_colors)
        if css_href is None and path is not None:
            css_href = relative_href(
                Path(path).with_suffix(".py"), css_path_for(path)
            )
        if write_css_file and path is not None:
            write_css(path, css_content)
    return generate(
        nodes,
        function_name,
        colors=colors,
        css_href=css_href,
    )


def output_path_for(source) -> Path:
    source = Path(source)
    return source.with_suffix(".py")


def build_file(source, output=None, colors=None) -> Path:
    source = Path(source)
    if not source.exists():
        raise NtgBuildError("file not found", path=source)
    text = source.read_text(encoding="utf-8-sig")
    generated = build_source(text, path=source, colors=colors)
    target = Path(output) if output is not None else output_path_for(source)
    target.write_text(generated, encoding="utf-8")
    return target
