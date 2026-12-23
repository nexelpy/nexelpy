import pytest

from ntg.codegen import generate
from ntg.errors import NtgBuildError, NtgSyntaxError
from ntg.parser import parse
from ntg.api import build_source


def compile_ntg(text, name="new"):
    return generate(parse(text), name)


def test_full_example():
    source = (
        'Plugin:()\n'
        'section(class="bg-red"):\n'
        "    h2: this is h2\n"
        "    p: this is p\n"
        "    span: this is span\n"
        "    li: this is li 1\n"
        "    li: this is li 2\n"
        "    li: this is li 3\n"
        '    div(class="flex=col"):\n'
        "        h3:this is h3\n"
        "        p:this is another paragraph in div\n"
    )
    expected = (
        "from nexelpy import Plugin\n"
        "\n"
        "async def new():\n"
        "    x = Plugin(__file__)\n"
        '    with x.section(class="bg-red"):\n'
        '        x.h2("this is h2")\n'
        '        x.p("this is p")\n'
        '        x.span("this is span")\n'
        "        with x.ul():\n"
        '            x.li("this is li 1")\n'
        '            x.li("this is li 2")\n'
        '            x.li("this is li 3")\n'
        '        with x.div(class="flex=col"):\n'
        '            x.h3("this is h3")\n'
        '            x.p("this is another paragraph in div")\n'
        "    return x.RESPONSE()\n"
    )
    assert compile_ntg(source) == expected


def test_explicit_ul_is_not_wrapped_again():
    source = 'ul(class="list"):\n    li: one\n    li: two\n'
    result = compile_ntg(source)
    assert 'with x.ul(class="list"):' in result
    assert result.count("x.ul(") == 1


def test_single_li_is_wrapped():
    result = compile_ntg("li: only\n")
    assert "with x.ul():" in result
    assert 'x.li("only")' in result


def test_leaf_and_container():
    result = compile_ntg("br:\nimg(src=\"a.png\")\n")
    assert "x.br()" in result
    assert 'x.img(src="a.png")' in result


def test_comment_is_copied():
    result = compile_ntg("# top\np: x\n")
    assert "    # top" in result


def test_invalid_function_name_raises():
    with pytest.raises(NtgBuildError):
        build_source("p: x\n", path="my-page.ntg")


def test_colon_attributes_shape_output():
    source = (
        'Plugin:()\n'
        'section:(Class="bg-red"):\n'
        "    h2: hello\n"
        "    li: a\n"
        "    li: b\n"
        "    div:(Class=\"flex=col\"):\n"
        "        h3:hi\n"
    )
    expected = (
        "from nexelpy import Plugin\n"
        "\n"
        "async def new():\n"
        "    x = Plugin(__file__)\n"
        '    with x.section(Class="bg-red"):\n'
        '        x.h2("hello")\n'
        "        with x.ul():\n"
        '            x.li("a")\n'
        '            x.li("b")\n'
        '        with x.div(Class="flex=col"):\n'
        '            x.h3("hi")\n'
        "    return x.RESPONSE()\n"
    )
    assert compile_ntg(source) == expected


def test_raw_code_block_is_emitted_as_text():
    source = (
        "pre:\n"
        "    code:\n"
        "        app = Nexelpy(__file__)\n"
        "        NTG(__file__)\n"
        "        app.run()\n"
    )
    result = compile_ntg(source)
    assert 'x.code("app = Nexelpy(__file__)\\nNTG(__file__)\\napp.run()")' in result


def test_highlighted_code_uses_raw_html():
    source = "code/py: print(123)\n"
    result = generate(
        parse(source),
        "new",
        colors={"c-call:#fff": ["print"], "c-num:#123": ["123"]},
        css_href="/ntg.css",
    )
    assert (
        'x.link(parent=x.headTag, rel="stylesheet", href=x.url("/ntg.css"))'
        in result
    )
    assert "with x.pre():" in result
    assert "with x.code():" in result
    assert "x.raw_html(" in result
    assert '<span class=\\"c-call\\">print</span>' in result
    assert '<span class=\\"c-num\\">123</span>' in result


def test_function_signature_from_params():
    source = 'Plugin:(lang, username="alex")\nsection:\n    p: x\n'
    result = generate(parse(source), "indexNTG")
    assert 'async def indexNTG(lang, username="alex"):' in result


def test_no_params_defaults_to_widget():
    result = generate(parse("p: x\n"), "new")
    assert "def new(view):" in result
    assert "    x = view\n" in result
    assert "    return x\n" in result
    assert "from nexelpy import Plugin" not in result


def test_plugin_without_params_keeps_async_signature():
    result = generate(parse("Plugin:\np: x\n"), "new")
    assert "async def new():" in result
    assert "    x = Plugin(__file__)\n" in result
    assert "    return x.RESPONSE()\n" in result


def test_widget_header_prepends_view_parameter():
    source = 'Widget:(lang, count=2)\nsection:\n    p: x\n'
    result = generate(parse(source), "page")
    assert "def page(view, lang, count=2):" in result
    assert "    x = view\n" in result
    assert "    return x\n" in result
    assert "from nexelpy import Plugin" not in result


def test_widget_header_without_params():
    source = "Widget:\np: x\n"
    result = generate(parse(source), "page")
    assert "def page(view):" in result


def test_widget_header_without_colon():
    source = "Widget(lang)\np: x\n"
    result = generate(parse(source), "page")
    assert "def page(view, lang):" in result


def test_widget_rejects_view_parameter_name():
    with pytest.raises(NtgSyntaxError):
        parse("Widget:(view)\np: x\n")


def test_widget_definition_is_emitted_above_render_function():
    source = (
        "Plugin:()\n"
        "def some_tag(a,b):\n"
        "    div:\n"
        "        h1: this is title {a}\n"
        "        p: this is paragraph {b}\n"
        "\n"
        "section:\n"
        '    callFunc:some_tag(a="widget",b="widget")\n'
    )
    result = compile_ntg(source)
    expected = (
        "from nexelpy import Plugin\n"
        "\n"
        "def some_tag(a,b, __nexel__):\n"
        "    with __nexel__.div():\n"
        '        __nexel__.h1(f"this is title {a}")\n'
        '        __nexel__.p(f"this is paragraph {b}")\n'
        "\n"
        "async def new():\n"
        "    x = Plugin(__file__)\n"
        "    with x.section():\n"
        '        some_tag(a="widget",b="widget", __nexel__=x)\n'
        "    return x.RESPONSE()\n"
    )
    assert result == expected


def test_widget_call_without_attributes_passes_renderer_only():
    source = "def w():\n    br:\n\ncallFunc:w\n"
    result = compile_ntg(source)
    assert "w(__nexel__=x)" in result
    assert "def w(__nexel__):" in result


def test_literal_braces_stay_in_fstring():
    result = compile_ntg("p: a {{b}} {c}\n")
    assert 'x.p(f"a {{b}} {c}")' in result


def test_widget_body_uses_nexel_renderer_for_nested_calls():
    source = "def outer(n):\n    div:\n        callFunc:inner(m=n)\n"
    result = compile_ntg(source)
    assert "inner(m=n, __nexel__=__nexel__)" in result


def test_call_site_code_annotation_highlights_argument():
    source = (
        "def coding(someCode):\n"
        "    pre:\n"
        "        code:{someCode}\n"
        "\n"
        "section:\n"
        '    callFunc:coding(someCode/py="""print(1)""")\n'
    )
    result = generate(
        parse(source), "new", colors={"c-call:#fff": ["print"]}
    )
    assert "def coding(someCode, __nexel__):" in result
    assert '__nexel__.code(f"{someCode}")' in result
    assert 'someCode="<span class=\\"c-call\\">print</span>' in result
    assert "__nexel__=x)" in result


def test_call_site_code_annotation_other_language():
    source = (
        "def coding(someCode):\n"
        "    pre:\n"
        "        code:{someCode}\n"
        "\n"
        "section:\n"
        '    callFunc:coding(someCode/html="""<div class="x">hi</div>""")\n'
    )
    result = generate(parse(source), "new")
    assert '<span class=\\"ntg-tag\\">div</span>' in result


def test_code_argument_triple_quoted_with_quotes_and_commas():
    source = (
        "def coding(someCode):\n"
        "    pre:\n"
        "        code:{someCode}\n"
        "\n"
        "section:\n"
        '    callFunc:coding(someCode/html="""'
        '<div style="a,b" data-x="1">hi</div>""")\n'
    )
    result = generate(parse(source), "new")
    assert '<span class=\\"ntg-tag\\">div</span>' in result
    assert '<span class=\\"ntg-string\\">\\"a,b\\"</span>' in result


def test_call_site_code_annotation_requires_literal():
    source = (
        "def coding(someCode):\n"
        "    pre:\n"
        "        code:{someCode}\n"
        "\n"
        "section:\n"
        "    callFunc:coding(someCode/py=value)\n"
    )
    with pytest.raises(NtgBuildError):
        compile_ntg(source)


def test_code_argument_is_dedented_and_flush_left():
    source = (
        "def coding(someCode):\n"
        "    pre:\n"
        "        code:{someCode}\n"
        "\n"
        "section:\n"
        '    callFunc:coding(someCode/py="""\n'
        '            print("a")\n'
        '            print("b")\n'
        '        """)\n'
    )
    result = generate(parse(source), "new", colors={"c:#fff": ["print"]})
    assert "\\n            <span" not in result
    assert '<span class=\\"c\\">print</span>' in result


def test_multiline_attributes_are_flattened_to_one_line():
    source = (
        "def coding(someCode):\n"
        "    pre:\n"
        '        code:(Class="bg=slate-19 p=0.5rem",\n'
        '        id="123"){someCode}\n'
        "\n"
        "section:\n"
        '    callFunc:coding(someCode/py="x=1")\n'
    )
    result = generate(parse(source), "new", colors={"c:#fff": ["x"]})
    assert (
        '__nexel__.code(f"{someCode}", Class="bg=slate-19 p=0.5rem", id="123")'
        in result
    )


def test_quoted_text_interpolates_as_fstring():
    result = compile_ntg('h1:"this is h1"\np:"{number} is gt 5"\n')
    assert 'x.h1("this is h1")' in result
    assert 'x.p(f"{number} is gt 5")' in result


def test_raw_python_line_passthrough():
    source = (
        "Plugin:()\n"
        'h1:"this is h1"\n'
        "number=5\n"
        "if number > 5:\n"
        '     p:"{number} is gt 5"\n'
    )
    expected = (
        "from nexelpy import Plugin\n"
        "\n"
        "async def new():\n"
        "    x = Plugin(__file__)\n"
        '    x.h1("this is h1")\n'
        "    number=5\n"
        "    if number > 5:\n"
        '        x.p(f"{number} is gt 5")\n'
        "    return x.RESPONSE()\n"
    )
    assert compile_ntg(source) == expected
