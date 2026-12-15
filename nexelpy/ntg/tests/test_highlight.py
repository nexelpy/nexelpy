from ntg.highlight import render_code
from ntg.highlight.python_lexer import tokenize_python


def test_python_token_categories():
    tokens, error = tokenize_python("def f(x):\n    return print(x)\n")
    assert error is None
    kinds = {(token.text, token.kind) for token in tokens}
    assert ("def", "storage") in kinds
    assert ("f", "def") in kinds
    assert ("x", "param") in kinds
    assert ("return", "kw") in kinds
    assert ("print", "call") in kinds


def test_colors_map_words_to_classes():
    result = render_code(
        "print(123)",
        "py",
        colors={"c-call:#fff": ["print"], "c-num:#123456": ["123"]},
    )
    assert '<span class="c-call">print</span>' in result
    assert '<span class="c-num">123</span>' in result


def test_default_theme_produces_spans():
    result = render_code("print(123)", "py")
    assert '<span class="ntg-call">print</span>' in result
    assert '<span class="ntg-number">123</span>' in result


def test_custom_words_override_default_theme():
    result = render_code(
        "print(123)", "py", colors={"c-call:#fff": ["print"]}
    )
    assert '<span class="c-call">print</span>' in result
    assert "ntg-call" not in result


def test_html_is_escaped():
    result = render_code("a < b", "py")
    assert "&lt;" in result
    assert "< b" not in result


def test_invalid_python_falls_back_to_plain_text():
    result = render_code(
        "'unterminated", "py", colors={"c-str:#fff": ["x"]}
    )
    assert result == "'unterminated"
    assert "<span" not in result


def test_generic_lexer_for_unknown_language():
    result = render_code(
        "let x = 1;",
        "js",
        colors={"c-kw:#fff": ["let"], "c-num:#fff": ["1"]},
    )
    assert '<span class="c-kw">let</span>' in result
    assert '<span class="c-num">1</span>' in result


def test_strings_inside_decorators_stay_strings():
    tokens, error = tokenize_python(
        '@app.route("/home", methods=["GET"])\n'
        "def home():\n"
        '    return "hello"\n'
    )
    assert error is None
    kinds = {(token.text, token.kind) for token in tokens}
    assert ('"/home"', "str") in kinds
    assert ('"GET"', "str") in kinds
    assert ("app", "decorator") in kinds
    assert ("methods", "name") in kinds


def test_html_tokens():
    from ntg.highlight.html_lexer import tokenize_html

    code = (
        '<!DOCTYPE html>\n'
        '<a href="/home" data-x=1>Home</a>\n'
        "<!-- c -->\n"
    )
    tokens = tokenize_html(code)
    kinds = {(token.text, token.kind) for token in tokens}
    assert ("<!DOCTYPE html>", "doctype") in kinds
    assert ("a", "tag") in kinds
    assert ("href", "name") in kinds
    assert ('"/home"', "str") in kinds
    assert ("1", "str") in kinds
    assert ("<!-- c -->", "comment") in kinds


def test_html_render_uses_theme_classes():
    result = render_code('<div class="box">x</div>', "html")
    assert '<span class="ntg-tag">div</span>' in result
    assert '<span class="ntg-name">class</span>' in result
    assert '<span class="ntg-string">"box"</span>' in result


def test_html_text_between_tags_is_themed():
    result = render_code("<h1>this is h1</h1>", "html")
    assert '<span class="ntg-text">this is h1</span>' in result


def test_html_text_color_can_be_overridden():
    from ntg.css import build_css

    css = build_css({"ntg-text": "#ffcc00"})
    assert ".ntg-text { color: #ffcc00; }" in css


def test_css_tokens():
    from ntg.highlight.css_lexer import tokenize_css

    code = '.box { color: #fff; margin: 0 1rem; }\n@media (max-width:600px) {}\n'
    tokens = tokenize_css(code)
    kinds = {(token.text, token.kind) for token in tokens}
    assert ("box", "selector") in kinds
    assert ("color", "property") in kinds
    assert ("#fff", "num") in kinds
    assert ("1rem", "num") in kinds
    assert ("@media", "kw") in kinds


def test_css_render_uses_theme_classes():
    result = render_code(".box { color: red; }", "css")
    assert '<span class="ntg-selector">box</span>' in result
    assert '<span class="ntg-property">color</span>' in result


def test_js_tokens():
    from ntg.highlight.js_lexer import tokenize_js

    code = (
        "// c\n"
        "import { foo } from './m.js';\n"
        "const x = 42;\n"
        "function greet(name) { console.log('hi'); }\n"
    )
    tokens = tokenize_js(code)
    kinds = {(token.text, token.kind) for token in tokens}
    assert ("// c", "comment") in kinds
    assert ("import", "storage") in kinds
    assert ("const", "storage") in kinds
    assert ("greet", "def") in kinds
    assert ("42", "num") in kinds
    assert ("console", "builtin") in kinds
    assert ("log", "attr") in kinds
    assert ("'hi'", "str") in kinds


def test_js_render_uses_theme_classes():
    result = render_code("const x = 1;", "js")
    assert '<span class="ntg-storage">const</span>' in result
    assert '<span class="ntg-number">1</span>' in result
