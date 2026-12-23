import pytest

from ntg.errors import NtgSyntaxError
from ntg.parser import (
    Comment,
    FuncDef,
    Params,
    RawLine,
    Tag,
    WidgetCall,
    parse,
)


def test_basic_tree():
    nodes = parse(
        'section(class="bg-red"):\n'
        "    h2: this is h2\n"
        "    p: this is p\n"
    )
    assert len(nodes) == 1
    section = nodes[0]
    assert isinstance(section, Tag)
    assert section.name == "section"
    assert section.attrs == 'class="bg-red"'
    assert [child.name for child in section.children] == ["h2", "p"]
    assert section.children[0].text == "this is h2"


def test_attributes_are_kept_verbatim():
    nodes = parse('div(class="flex=col", data-id="a(b)c"):\n')
    assert nodes[0].attrs == 'class="flex=col", data-id="a(b)c"'


def test_colon_then_attributes_shape():
    nodes = parse('section:(Class="bg-red"):\n')
    assert nodes[0].name == "section"
    assert nodes[0].attrs == 'Class="bg-red"'
    assert nodes[0].text is None


def test_colon_attributes_with_text():
    nodes = parse('div:(Class="x"): hello\n')
    assert nodes[0].attrs == 'Class="x"'
    assert nodes[0].text == "hello"


def test_colon_attributes_without_trailing_colon():
    nodes = parse('img:(src="a.png")\n')
    assert nodes[0].name == "img"
    assert nodes[0].attrs == 'src="a.png"'
    assert nodes[0].text is None


def test_text_in_parentheses_stays_text():
    nodes = parse("p: (hello)\n")
    assert nodes[0].attrs is None
    assert nodes[0].text == "(hello)"


def test_empty_text_with_tag_body_is_children():
    nodes = parse("section:\n    p: x\n    span: y\n")
    assert nodes[0].text is None
    assert [child.name for child in nodes[0].children] == ["p", "span"]


def test_empty_text_with_raw_body_is_text_block():
    nodes = parse(
        "code:\n"
        "    from nexelpy import Nexelpy\n"
        "    app = Nexelpy(__file__)\n"
        "    NTG(__file__)\n"
        "    app.run()\n"
    )
    assert nodes[0].name == "code"
    assert nodes[0].children == []
    assert nodes[0].text == (
        "from nexelpy import Nexelpy\n"
        "app = Nexelpy(__file__)\n"
        "NTG(__file__)\n"
        "app.run()"
    )


def test_raw_block_keeps_relative_indentation():
    nodes = parse(
        "code:\n"
        "    def f():\n"
        "        return 1\n"
    )
    assert nodes[0].text == "def f():\n    return 1"


def test_nested_raw_block_with_pre_code():
    nodes = parse(
        'section:(Class="bg-red")\n'
        "    pre:\n"
        "        code:\n"
        "            app.run()\n"
    )
    pre = nodes[0].children[0]
    code = pre.children[0]
    assert code.name == "code"
    assert code.text == "app.run()"


def test_code_language_suffix():
    nodes = parse("code/py: print(123)\n")
    assert nodes[0].name == "code"
    assert nodes[0].lang == "py"
    assert nodes[0].text == "print(123)"


def test_plain_code_has_no_language():
    nodes = parse("code:\n    print(123)\n")
    assert nodes[0].name == "code"
    assert nodes[0].lang is None


def test_indented_code_block_keeps_colon_lines():
    nodes = parse(
        "code/py:\n"
        "    if x:\n"
        "        print(1)\n"
    )
    assert nodes[0].text == "if x:\n    print(1)"


def test_function_parameters():
    nodes = parse('Plugin:(lang, username="alex")\n\nsection:\n    p: x\n')
    assert isinstance(nodes[0], Params)
    assert nodes[0].raw == 'lang, username="alex"'
    assert nodes[0].kind == "plugin"
    assert nodes[1].name == "section"


def test_widget_header_parameters():
    nodes = parse('Widget:(lang, count=2)\nsection:\n    p: x\n')
    assert isinstance(nodes[0], Params)
    assert nodes[0].raw == "lang, count=2"
    assert nodes[0].kind == "widget"


def test_widget_header_without_colon():
    nodes = parse("Widget(lang)\nsection:\n    p: x\n")
    assert isinstance(nodes[0], Params)
    assert nodes[0].raw == "lang"
    assert nodes[0].kind == "widget"


def test_widget_header_without_params():
    nodes = parse("Widget:\nsection:\n    p: x\n")
    assert isinstance(nodes[0], Params)
    assert nodes[0].raw == ""
    assert nodes[0].kind == "widget"


def test_widget_header_rejects_reserved_view_param():
    with pytest.raises(NtgSyntaxError):
        parse("Widget:(view)\nsection:\n    p: x\n")


def test_function_parameters_without_defaults():
    nodes = parse("Plugin:(lang)\nsection:\n    p: x\n")
    assert isinstance(nodes[0], Params)
    assert nodes[0].raw == "lang"


def test_plugin_parameters_empty():
    nodes = parse("Plugin:()\nsection:\n    p: x\n")
    assert isinstance(nodes[0], Params)
    assert nodes[0].raw == ""


def test_plugin_parameters_multiline():
    nodes = parse('Plugin:(lang,\n    username="alex")\nsection:\n    p: x\n')
    assert isinstance(nodes[0], Params)
    assert nodes[0].raw == 'lang,\n    username="alex"'


def test_invalid_function_parameters_raise():
    with pytest.raises(NtgSyntaxError):
        parse("Plugin:(1lang)\nsection:\n    p: x\n")


def test_parameters_must_be_first():
    with pytest.raises(NtgSyntaxError):
        parse("section:\n(lang)\n")


def test_bare_text_is_single_line_and_continuation_is_raw():
    nodes = parse(
        "p: hello\n"
        "   world\n"
        "\n"
        "   again\n"
        "h2: next\n"
    )
    assert nodes[0].text == "hello"
    assert [child.text for child in nodes[0].children] == ["world", "again"]
    assert nodes[1].name == "h2"


def test_text_that_looks_like_a_tag_is_a_tag():
    nodes = parse("p: hello\nNote: text\n")
    assert nodes[0].text == "hello"
    assert nodes[1].name == "Note"
    assert nodes[1].text == "text"


def test_empty_tag():
    nodes = parse("br:\n")
    assert nodes[0].name == "br"
    assert nodes[0].text is None
    assert nodes[0].children == []


def test_comments_do_not_change_structure():
    nodes = parse(
        "section:\n"
        "    # inside\n"
        "    p: x\n"
        "# outside\n"
    )
    assert isinstance(nodes[0].children[0], Comment)
    assert nodes[0].children[1].name == "p"
    assert isinstance(nodes[1], Comment)


def test_bad_dedent_raises():
    with pytest.raises(NtgSyntaxError):
        parse(
            "section:\n"
            "    div:\n"
            "        p: x\n"
            "      h2: y\n"
        )


def test_unclosed_attribute_parens_raises():
    with pytest.raises(NtgSyntaxError):
        parse('div(class="x":\n')


def test_widget_call_is_parsed_as_leaf():
    nodes = parse('section:\n    callFunc:some_tag(a="widget",b="widget")\n')
    call = nodes[0].children[0]
    assert isinstance(call, WidgetCall)
    assert call.name == "some_tag"
    assert call.attrs == 'a="widget",b="widget"'


def test_widget_call_without_attributes():
    nodes = parse("callFunc:some_tag\n")
    assert isinstance(nodes[0], WidgetCall)
    assert nodes[0].name == "some_tag"
    assert nodes[0].attrs is None


def test_funcdef_is_top_level_with_indented_children():
    nodes = parse(
        "def some_tag(a,b):\n"
        "    div:\n"
        "        h1: this is title {a}\n"
        "\n"
        "section:\n"
        "    p: x\n"
    )
    assert isinstance(nodes[0], FuncDef)
    assert nodes[0].name == "some_tag"
    assert nodes[0].params == "a,b"
    assert [child.name for child in nodes[0].children] == ["div"]
    assert nodes[1].name == "section"


def test_funcdef_must_start_at_column_zero():
    with pytest.raises(NtgSyntaxError):
        parse("section:\n    def f(a):\n        p: x\n")


def test_funcdef_params_are_verbatim():
    nodes = parse("def w(a, b=2):\n    p: x\n")
    assert isinstance(nodes[0], FuncDef)
    assert nodes[0].params == "a, b=2"


def test_multiline_attribute_group_is_joined():
    nodes = parse(
        "section:(Class=\"x\",\n"
        "         data-id=\"y\"):\n"
        "    p: hi\n"
    )
    assert nodes[0].attrs == 'Class="x",\n         data-id="y"'
    assert nodes[0].children[0].name == "p"


def test_multiline_widget_argument_with_triple_quotes():
    nodes = parse(
        'section:\n'
        '    callFunc:coding("""print(1)\n'
        '    print(2)""")\n'
    )
    call = nodes[0].children[0]
    assert isinstance(call, WidgetCall)
    assert call.name == "coding"
    assert 'print(1)' in call.attrs and 'print(2)' in call.attrs


def test_quoted_single_line_text():
    nodes = parse('h1:"this is h1"\n')
    assert nodes[0].text == "this is h1"


def test_single_quoted_text():
    nodes = parse("h2:'hello'\n")
    assert nodes[0].text == "hello"


def test_triple_quoted_text_is_dedented():
    nodes = parse('p:"""\n        line one\n        line two\n    """\n')
    assert nodes[0].text == "line one\nline two"


def test_python_escape_in_quoted_text():
    nodes = parse('p:"a\\tb"\n')
    assert nodes[0].text == "a\tb"


def test_raw_python_line_is_kept_verbatim():
    nodes = parse("number=5\n")
    assert isinstance(nodes[0], RawLine)
    assert nodes[0].text == "number=5"


def test_python_keyword_line_is_raw_even_with_colon():
    nodes = parse("else:\n    p: no\n")
    assert isinstance(nodes[0], RawLine)
    assert nodes[0].text == "else:"
    assert nodes[0].children[0].name == "p"


def test_tag_nested_under_python_block():
    nodes = parse("if x > 1:\n    p: yes\n")
    assert isinstance(nodes[0], RawLine)
    assert nodes[0].text == "if x > 1:"
    assert nodes[0].children[0].name == "p"


def test_inline_raw_code_does_not_swallow_next_definition():
    nodes = parse(
        'code/html:<h1 id=1>x</h1>\n'
        "def coding(code):\n"
        "    pre:\n"
        "        code:{code}\n"
    )
    assert nodes[0].name == "code"
    assert nodes[0].text == "<h1 id=1>x</h1>"
    assert isinstance(nodes[1], FuncDef)


def test_widget_call_requires_parentheses():
    with pytest.raises(NtgSyntaxError):
        parse("def d1():\n    p: x\n\nd1:\n    p: y\n")


def test_widget_call_with_parentheses_is_a_block():
    nodes = parse("def d1():\n    p: x\n\nd1():\n    p: y\n")
    assert nodes[1].name == "d1"
    assert nodes[1].children[0].name == "p"
