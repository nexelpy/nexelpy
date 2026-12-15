from __future__ import annotations

import html
import logging

from ..css import DEFAULT_THEME, parse_colors
from .css_lexer import tokenize_css
from .html_lexer import tokenize_html
from .js_lexer import tokenize_js
from .python_lexer import tokenize_python
from .regex_lexer import tokenize_generic

LOGGER = logging.getLogger("ntg.highlight")

PYTHON_LANGS = {"py", "python", "py3"}
HTML_LANGS = {"html", "htm", "xhtml", "xml", "svg"}
CSS_LANGS = {"css"}
JS_LANGS = {"js", "javascript", "mjs", "cjs", "jsx"}


def render_code(code, lang="py", colors=None):
    """Return the inner HTML (spans only) for a code block."""
    lang = (lang or "py").lower()
    if lang in PYTHON_LANGS:
        tokens, error = tokenize_python(code)
        if tokens is None:
            LOGGER.warning(
                "ntg: cannot tokenize %s code (%s); rendering plain text",
                lang,
                error,
            )
            return html.escape(code, quote=False)
    elif lang in HTML_LANGS:
        tokens = tokenize_html(code)
    elif lang in CSS_LANGS:
        tokens = tokenize_css(code)
    elif lang in JS_LANGS:
        tokens = tokenize_js(code)
    else:
        tokens = tokenize_generic(code)

    word_map, _ = parse_colors(colors)
    tokens.sort(key=lambda token: token.start)

    segments = []

    def add(css_class, text):
        if not text:
            return
        if segments and segments[-1][0] == css_class:
            segments[-1] = (css_class, segments[-1][1] + text)
        else:
            segments.append((css_class, text))

    position = 0
    for token in tokens:
        if token.start < position:
            continue
        add(None, code[position:token.start])
        css_class = word_map.get(token.text) or DEFAULT_THEME.get(token.kind)
        add(css_class, token.text)
        position = token.end
    add(None, code[position:])

    rendered = []
    for css_class, text in segments:
        escaped = html.escape(text, quote=False)
        if css_class:
            rendered.append(
                f'<span class="{html.escape(css_class, quote=True)}">{escaped}</span>'
            )
        else:
            rendered.append(escaped)
    return "".join(rendered)
