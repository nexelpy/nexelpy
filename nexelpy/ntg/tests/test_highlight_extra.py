from ntg.highlight import render_code
from ntg.highlight.css_lexer import tokenize_css
from ntg.highlight.html_lexer import tokenize_html
from ntg.highlight.js_lexer import tokenize_js
from ntg.highlight.python_lexer import _abs, tokenize_python


def _kinds(tokens):
    return {(token.text, token.kind) for token in tokens}


def test_abs_helpers():
    assert _abs([0, 5], 0, 3) == 0
    assert _abs([0, 5], 99, 0) == 5
    assert _abs([0, 5], 2, 1) == 6


def test_python_comment_and_dunder_builtin():
    tokens, error = tokenize_python("# note\nprint(__file__)\n")
    assert error is None
    kinds = _kinds(tokens)
    assert ("# note", "comment") in kinds
    assert ("__file__", "builtin") in kinds


def test_python_class_and_constants():
    tokens, error = tokenize_python("class A:\n    x = True\n    y = None\n")
    assert error is None
    kinds = _kinds(tokens)
    assert ("A", "class") in kinds
    assert ("True", "const") in kinds
    assert ("None", "const") in kinds


def test_python_ast_failure_falls_back_to_tokenize():
    tokens, error = tokenize_python("x =\n")
    assert error is None
    assert any(token.text == "x" for token in tokens)


def test_html_escaped_quote_and_unterminated():
    tokens = tokenize_html('<div class="a\\"b">x</div>')
    assert ('"a\\"b"', "str") in _kinds(tokens)
    tokens = tokenize_html('<div class="unterminated')
    assert any(token.kind == "str" for token in tokens)


def test_html_entity_and_self_closing():
    tokens = tokenize_html("a &amp; b <img src=\"x\"/>")
    kinds = _kinds(tokens)
    assert ("&amp;", "entity") in kinds
    assert ("/", "punct") in kinds


def test_html_attr_without_value_and_spacing():
    tokens = tokenize_html("<div foo bar= >x</div>")
    kinds = _kinds(tokens)
    assert ("foo", "name") in kinds
    assert ("bar", "name") in kinds


def test_html_stray_equals_in_tag():
    tokens = tokenize_html("<div =x>")
    assert ("div", "tag") in _kinds(tokens)


def test_html_unterminated_tag():
    tokens = tokenize_html("<div")
    assert ("div", "tag") in _kinds(tokens)


def test_css_string_comment_and_combinator():
    code = '/* c */ .a > .b { content: "x\\"y"; }'
    kinds = _kinds(tokenize_css(code))
    assert ("/* c */", "comment") in kinds
    assert (">", "op") in kinds
    assert ('"x\\"y"', "str") in kinds


def test_css_unterminated_string():
    tokens = tokenize_css('.a { content: "unterminated }')
    assert any(token.kind == "str" for token in tokens)


def test_css_value_context_unknown_punct():
    kinds = _kinds(tokenize_css(".a { x: &; }"))
    assert ("&", "punct") in kinds


def test_css_property_branch_punctuation():
    code = ".a { *zoom: 1; +x: 2; &y: 3; }"
    kinds = _kinds(tokenize_css(code))
    assert ("*", "punct") in kinds
    assert ("+", "op") in kinds
    assert ("&", "punct") in kinds


def test_css_important_and_functions():
    code = ".a { width: calc(1px + 2px) !important; }"
    kinds = _kinds(tokenize_css(code))
    assert ("!important", "kw") in kinds
    assert ("(", "punct") in kinds
    assert ("+", "op") in kinds


def test_js_string_escape_and_unterminated():
    tokens = tokenize_js('"a\\"b"')
    assert ('"a\\"b"', "str") in _kinds(tokens)
    tokens = tokenize_js("'unterminated")
    assert any(token.kind == "str" for token in tokens)


def test_js_block_comment_and_multichar_operator():
    tokens = tokenize_js("/* c */ a => b")
    kinds = _kinds(tokens)
    assert ("/* c */", "comment") in kinds
    assert ("=>", "op") in kinds


def test_js_constants_and_keywords():
    tokens = tokenize_js("if (true) return null;")
    kinds = _kinds(tokens)
    assert ("if", "kw") in kinds
    assert ("true", "const") in kinds
    assert ("null", "const") in kinds


def test_js_unknown_char_is_punct():
    tokens = tokenize_js("@x")
    assert ("@", "punct") in _kinds(tokens)


def test_generic_lexer_covers_all_patterns():
    code = '// c\nx = "s" + 12.5 + 0xFF; (a, b) @'
    result = render_code(code, "ruby")
    assert '<span class="ntg-comment">// c</span>' in result
    assert '<span class="ntg-string">"s"</span>' in result
    assert '<span class="ntg-number">12.5</span>' in result
    assert '<span class="ntg-name">x</span>' in result
    assert '<span class="ntg-operator">+</span>' in result
    assert '<span class="ntg-punct">;</span>' in result
