import pytest

from ntg.api import build_source
from ntg.codegen import _flatten_attrs, generate, has_highlighted_code
from ntg.errors import NtgBuildError
from ntg.parser import parse


def compile_ntg(text, name="new", **kwargs):
    return generate(parse(text), name, **kwargs)


def test_flatten_attrs_keeps_escaped_quote():
    attrs = 'a="x\\"y",\n b=2'
    assert _flatten_attrs(attrs) == 'a="x\\"y", b=2'


def test_flatten_attrs_space_before_quote():
    assert _flatten_attrs('a=1\n"b"') == 'a=1 "b"'


def test_code_argument_non_string_literal_raises():
    source = (
        "def coding(x):\n"
        "    pre:\n"
        "        code:{x}\n"
        "\n"
        "section:\n"
        "    callFunc:coding(x/py=123)\n"
    )
    with pytest.raises(NtgBuildError):
        compile_ntg(source)


def test_widget_with_code_arg_and_extra_arg():
    source = (
        "def coding(x, y):\n"
        "    pre:\n"
        "        code:{x}\n"
        "\n"
        "section:\n"
        '    callFunc:coding(x/py="print(1)", y=2)\n'
    )
    result = compile_ntg(source, colors={"c:#fff": ["print"]})
    assert 'x="<span class=\\"c\\">print</span>' in result
    assert "y=2, __nexel__=x)" in result


def test_comment_inside_list_run():
    result = compile_ntg("li: a\n# note\nli: b\n")
    assert "with x.ul():" in result
    assert "# note" in result
    assert 'x.li("a")' in result


def test_comment_then_non_li_is_not_run():
    result = compile_ntg("# note\np: x\n")
    assert "x.ul()" not in result
    assert "# note" in result


def test_multiple_comments_between_li():
    result = compile_ntg("li: a\n# c1\n# c2\nli: b\n")
    assert "with x.ul():" in result
    assert "# c1" in result and "# c2" in result
    assert 'x.li("b")' in result


def test_trailing_comment_after_li_ends_run():
    result = compile_ntg("li: a\n# trailing\n")
    assert "with x.ul():" in result
    assert 'x.li("a")' in result
    assert "# trailing" in result


def test_highlighted_code_without_text():
    result = compile_ntg("code/py:\n")
    assert "x.code()" in result
    assert "raw_html" not in result


def test_highlighted_code_placeholder_raises():
    with pytest.raises(NtgBuildError):
        compile_ntg("code/py:{param}\n")


def test_highlighted_code_under_pre():
    result = compile_ntg(
        "pre:\n    code/py: print(1)\n", colors={"c:#fff": ["print"]}
    )
    assert "with x.pre():" in result
    assert "with x.code():" in result
    assert "x.raw_html(" in result


def test_has_highlighted_code_inside_funcdef():
    nodes = parse(
        "def w():\n    code/py: print(1)\n\nsection:\n    callFunc:w\n"
    )
    assert has_highlighted_code(nodes) is True


def test_has_highlighted_code_inside_tag():
    nodes = parse("div:\n    code/py: print(1)\n")
    assert has_highlighted_code(nodes) is True


def test_build_source_emits_css_for_nested_highlight(tmp_path):
    generated = build_source(
        "def w():\n    code/py: print(1)\n\nsection:\n    callFunc:w\n",
        path=str(tmp_path / "page.ntg"),
    )
    assert "async def page():" in generated
    assert 'href=x.url("./ntg.css")' in generated
