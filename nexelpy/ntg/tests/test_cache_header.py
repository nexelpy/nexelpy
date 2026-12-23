from ntg.codegen import generate
from ntg.parser import Params, SearchDirective, parse


def compile_ntg(text, name="page"):
    return generate(parse(text), name)


def test_search_capital_with_parentheses():
    nodes = parse('Search("/search-test")\nsection:\n    p:"x"\n')
    assert isinstance(nodes[0], SearchDirective)
    assert nodes[0].url == "/search-test"


def test_widget_header_without_colon():
    nodes = parse("Widget()\nsection:\n    p:\"x\"\n")
    assert isinstance(nodes[0], Params)
    assert nodes[0].kind == "widget"
    assert nodes[0].raw == ""
    assert nodes[0].cache is False


def test_cache_decorator_before_widget():
    nodes = parse('@cache\nWidget()\nSearch("/search-test")\nsection:\n    p:"x"\n')
    assert isinstance(nodes[0], Params)
    assert nodes[0].cache is True
    assert isinstance(nodes[1], SearchDirective)
    assert nodes[1].url == "/search-test"
    result = compile_ntg(
        '@cache\nWidget()\nSearch("/search-test")\nsection:\n    p:"x"\n'
    )
    assert "from functools import cache" in result
    assert "@cache\ndef page(view):" in result


def test_cache_decorator_before_plugin():
    result = compile_ntg(
        '@cache\nPlugin(lang)\nSearch("/x")\nsection:\n    p:"{lang}"\n'
    )
    assert result.startswith(
        "from nexelpy import Plugin\nfrom functools import cache\n"
    )
    assert "@cache\nasync def page(lang):" in result


def test_no_cache_does_not_import_functools():
    result = compile_ntg('Widget()\nsection:\n    p:"x"\n')
    assert "functools" not in result
    assert "@cache" not in result
