import pytest

from ntg.errors import NtgSyntaxError
from ntg.parser import (
    Comment,
    RawLine,
    parse,
    parse_tag_line,
    parse_widget_line,
    split_params,
)


def test_scan_parens_handles_escaped_quote():
    nodes = parse('div(data-x="a\\"b"):\n')
    assert nodes[0].attrs == 'data-x="a\\"b"'


def test_split_params_unclosed_triple_quote():
    parts = split_params('a="""unterminated')
    assert parts == ['a="""unterminated']


def test_split_params_escaped_quote_and_brackets():
    parts = split_params('a="x\\"y", b=[1, 2], c=(3, 4)')
    assert parts == ['a="x\\"y"', " b=[1, 2]", " c=(3, 4)"]


def test_parse_tag_line_non_tag_returns_none():
    assert parse_tag_line("123 abc") is None


def test_parse_tag_line_unclosed_second_shape():
    with pytest.raises(NtgSyntaxError):
        parse_tag_line('div:("x"')


def test_tail_skips_spaces_before_colon():
    name, lang, attrs, text, has_colon = parse_tag_line('div(x="1") : hi')
    assert (name, attrs, text, has_colon) == ("div", 'x="1"', " hi", True)


def test_tail_without_colon_and_text():
    name, lang, attrs, text, has_colon = parse_tag_line('div(x="1") hi')
    assert (attrs, text, has_colon) == ('x="1"', "hi", True)


def test_parse_widget_line_non_widget_returns_none():
    assert parse_widget_line("nope") is None


def test_widget_unclosed_parens_raises():
    with pytest.raises(NtgSyntaxError):
        parse_widget_line('callFunc:w("x"')


def test_widget_unexpected_trailing_text_raises():
    with pytest.raises(NtgSyntaxError):
        parse_widget_line("callFunc:w junk")


def test_leading_blank_lines_before_plugin_params():
    nodes = parse('\n\nPlugin:(lang)\nsection:\n    p: x\n')
    assert nodes[0].raw == "lang"


def test_file_with_only_comments_has_no_params():
    nodes = parse("# just a comment\n\n")
    assert nodes == [] or all(isinstance(n, Comment) for n in nodes)


def test_plugin_params_must_be_column_zero():
    with pytest.raises(NtgSyntaxError):
        parse(" Plugin:(lang)\nsection:\n    p: x\n")


def test_plugin_without_parens_and_no_params():
    nodes = parse("Plugin:\nsection:\n    p: x\n")
    assert nodes[0].raw == ""


def test_plugin_without_parens_but_text_raises():
    with pytest.raises(NtgSyntaxError):
        parse("Plugin: junk\nsection:\n    p: x\n")


def test_plugin_unclosed_params_raises():
    with pytest.raises(NtgSyntaxError):
        parse("Plugin:(lang\nsection:\n    p: x\n")


def test_plugin_trailing_text_raises():
    with pytest.raises(NtgSyntaxError):
        parse("Plugin:(lang) junk\nsection:\n    p: x\n")


def test_funcdef_unclosed_parens_raises():
    with pytest.raises(NtgSyntaxError):
        parse("def f(a\n    p: x\n")


def test_funcdef_missing_colon_raises():
    with pytest.raises(NtgSyntaxError):
        parse("def f(a) junk\n    p: x\n")


def test_unclosed_triple_quoted_text_raises():
    with pytest.raises(NtgSyntaxError):
        parse('p:"""abc\n')


def test_invalid_quoted_text_raises():
    with pytest.raises(NtgSyntaxError):
        parse('p:"abc\n')


def test_raw_body_without_indent_is_empty():
    nodes = parse("code:\nnext: x\n")
    assert nodes[0].name == "code"
    assert nodes[0].text is None
    assert nodes[1].name == "next"


def test_raw_body_keeps_blank_lines_and_trims_trailing():
    nodes = parse("code:\n    a\n\n    b\n\n\nafter: x\n")
    assert nodes[0].text == "a\n\nb"
    assert nodes[1].name == "after"


def test_raw_body_breaks_on_dedent():
    nodes = parse("code:\n    a\nb: x\n")
    assert nodes[0].text == "a"
    assert nodes[1].name == "b"


def test_raw_body_at_eof_is_empty():
    nodes = parse("code:\n")
    assert nodes[0].text is None


def test_raw_body_only_blank_lines_is_empty():
    nodes = parse("code:\n\n\n")
    assert nodes[0].text is None


def test_unexpected_indent_raises():
    with pytest.raises(NtgSyntaxError):
        parse("    p: x\n")


def test_indented_comment_at_root():
    nodes = parse("    # floating\n")
    assert isinstance(nodes[0], Comment)


def test_indented_comment_under_raw_line():
    nodes = parse("if x:\n    # inner\n    p: y\n")
    assert isinstance(nodes[0], RawLine)
    assert isinstance(nodes[0].children[0], Comment)
