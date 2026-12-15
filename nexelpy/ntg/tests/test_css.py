import pytest

from ntg.css import (
    build_css,
    css_href_for,
    css_path_for,
    parse_colors,
    relative_href,
    write_css,
)
from ntg.errors import NtgBuildError


def test_parse_colors():
    word_map, class_colors = parse_colors(
        {"ntg-magenta:#730080": ["if", "from"]}
    )
    assert word_map == {"if": "ntg-magenta", "from": "ntg-magenta"}
    assert class_colors == {"ntg-magenta": "#730080"}


def test_build_css():
    css = build_css(
        {"ntg-magenta": "#730080", "ntg-green": "rgb(1,2,3)"},
        include_default=False,
    )
    assert css == (
        ".ntg-magenta { color: #730080; }\n"
        ".ntg-green { color: rgb(1,2,3); }\n"
    )


def test_build_css_includes_default_theme():
    css = build_css({})
    assert ".ntg-keyword { color: #C586C0; }" in css
    assert ".ntg-call { color: #DCDCAA; }" in css


def test_key_without_color_raises():
    with pytest.raises(NtgBuildError):
        parse_colors({"ntg-magenta": ["if"]})


def test_invalid_class_name_raises():
    with pytest.raises(NtgBuildError):
        parse_colors({"bad class:#fff": ["if"]})


def test_invalid_color_raises():
    with pytest.raises(NtgBuildError):
        parse_colors({"ntg-x:red; }": ["if"]})


def test_css_path_is_next_to_file(tmp_path):
    nested = tmp_path / "pages"
    nested.mkdir()
    assert css_path_for(nested / "x.ntg") == nested / "ntg.css"
    assert css_href_for(nested / "x.ntg") == "/ntg.css"


def test_relative_href_same_directory(tmp_path):
    plugin = tmp_path / "page.py"
    css = tmp_path / "ntg.css"
    assert relative_href(plugin, css) == "./ntg.css"


def test_relative_href_climbs_directories(tmp_path):
    deep = tmp_path / "views" / "docs" / "en" / "install"
    deep.mkdir(parents=True)
    plugin = deep / "stat.py"
    css = tmp_path / "ntg.css"
    assert relative_href(plugin, css) == "...../ntg.css"


def test_write_css_is_idempotent(tmp_path):
    (tmp_path / ".nexelpy").touch()
    target = write_css(tmp_path / "x.ntg", ".a { color: red; }\n")
    first = target.read_text(encoding="utf-8")
    write_css(tmp_path / "x.ntg", ".a { color: red; }\n")
    assert target.read_text(encoding="utf-8") == first
