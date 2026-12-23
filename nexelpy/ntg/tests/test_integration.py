"""End-to-end test of the whole NTG toolchain.

This is the test that matters to nexelpy: it builds a real project tree,
lets :class:`NTG` discover and compile every ``.ntg`` file, verifies the
generated Python compiles, then actually imports and runs the generated
plugin against a real ``nexelpy.Plugin`` and inspects the produced HTML.
"""

import asyncio
import importlib.util
import py_compile
import sys
from pathlib import Path
from unittest.mock import MagicMock

from starlette.requests import Request

from nexelpy import View
from nexelpy.mediator.request_proxy.request_object import (
    reset_request,
    set_request,
)
from ntg import NTG


PAGE_NTG = '''\
Plugin:(lang, count=2)

# a top-level comment
section:(Class="border=1px radius=1rem"):
    h2: "Hello {lang}"
    p: plain text {count}
    span: "quoted text"
    p:"""triple
    line"""
    br:
    li: one
    li: two
    ul:(Class="list"):
        li: three
    div:(Class="flex=col"):
        h3: nested
    code/py: print("hi")
    code/html:<h1 class="x">t</h1>
    code/css:.a { color: red; }
    code/js: const x = 1;
    if count > 1:
        p: many
    for i in range(2):
        span: {i}
    callFunc:badge(label="new")
    callFunc:block(code/py="""print(42)""")


def badge(label):
    strong: "{label}"


def block(code):
    pre:
        code:{code}
'''


def _make_request(root):
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [],
        "query_string": b"",
        "app": MagicMock(root_Path=str(root)),
    }
    return Request(scope)


def _import(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _build_project(tmp_path):
    (tmp_path / ".nexelpy").touch()
    (tmp_path / "main.py").write_text(
        "from nexelpy import NTG\nNTG(__file__)\n", encoding="utf-8"
    )
    (tmp_path / "page.ntg").write_text(PAGE_NTG, encoding="utf-8")

    # A subdirectory that owns its own NTG call must be left untouched.
    owned = tmp_path / "owned"
    owned.mkdir()
    (owned / "own.py").write_text(
        "from nexelpy import NTG\nNTG(__file__)\n", encoding="utf-8"
    )
    (owned / "sub.ntg").write_text("p: sub\n", encoding="utf-8")

    # A subdirectory whose Python cannot be parsed must still be scanned.
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "bad.py").write_text("def (:\n", encoding="utf-8")
    (broken / "b.ntg").write_text("p: broken\n", encoding="utf-8")

    # A subdirectory that calls NTG through an attribute must be pruned.
    attr = tmp_path / "attr"
    attr.mkdir()
    (attr / "main.py").write_text("nexelpy.NTG(__file__)\n", encoding="utf-8")
    (attr / "a.ntg").write_text("p: attr\n", encoding="utf-8")


def test_full_build_and_render(tmp_path):
    _build_project(tmp_path)

    plugin = NTG(tmp_path / "main.py", verbose=False)

    # Every reachable .ntg file is compiled next to itself.
    assert (tmp_path / "page.py").exists()
    assert (tmp_path / "broken" / "b.py").exists()
    # Pruned subtrees are left alone.
    assert not (tmp_path / "owned" / "sub.py").exists()
    assert not (tmp_path / "attr" / "a.py").exists()

    # One shared stylesheet next to the caller.
    assert (tmp_path / "ntg.css").exists()
    css = (tmp_path / "ntg.css").read_text(encoding="utf-8")
    assert ".ntg-keyword" in css

    results = plugin.results
    assert results["root"] == tmp_path
    assert tmp_path / "page.py" in results["built"]
    assert results["errors"] == []

    # The generated module must be valid Python.
    py_compile.compile(str(tmp_path / "page.py"), doraise=True)

    generated = (tmp_path / "page.py").read_text(encoding="utf-8")
    assert "async def page(lang, count=2):" in generated
    assert 'href=x.url("./ntg.css")' in generated
    assert "def badge(label, __nexel__):" in generated
    assert "def block(code, __nexel__):" in generated

    # Run the generated plugin against the real nexelpy Plugin and inspect HTML.
    token = set_request(_make_request(tmp_path))
    try:
        module = _import(tmp_path / "page.py", "ntg_itest_page")
        plugin_instance = asyncio.run(module.page(lang="en", count=3))
        html = plugin_instance.elementsContainer.build_tag
    finally:
        reset_request(token)
        sys.modules.pop("ntg_itest_page", None)

    assert "<section class='border=1px radius=1rem'>" in html
    assert "<h2>Hello en</h2>" in html
    assert "<p>plain text 3</p>" in html
    assert "<span>quoted text</span>" in html
    assert "<p>triple\n    line</p>" in html
    assert "<br/>" in html
    # Bare li siblings are auto-wrapped in a ul.
    assert "<ul><li>one</li><li>two</li></ul>" in html
    assert "<ul class='list'><li>three</li></ul>" in html
    assert "<div class='flex=col'><h3>nested</h3></div>" in html
    # Highlighted code becomes spans inside pre>code.
    assert '<span class="ntg-call">print</span>' in html
    assert '<span class="ntg-tag">h1</span>' in html
    assert '<span class="ntg-selector">a</span>' in html
    assert '<span class="ntg-storage">const</span>' in html
    # Raw Python control flow drives which tags render.
    assert "<p>many</p>" in html
    assert "<span>0</span><span>1</span>" in html
    # Widgets render through the shared renderer.
    assert "<strong>new</strong>" in html
    assert "<pre><code><span class=\"ntg-call\">print</span>" in html


def test_build_is_idempotent(tmp_path):
    _build_project(tmp_path)
    NTG(tmp_path / "main.py", verbose=False)
    second = NTG(tmp_path / "main.py", verbose=False)
    assert second.built == []
    assert tmp_path / "page.py" in second.unchanged


def test_widget_renders_into_passed_view(tmp_path):
    (tmp_path / ".nexelpy").touch()
    (tmp_path / "main.py").write_text(
        "from nexelpy import NTG\nNTG(__file__)\n", encoding="utf-8"
    )
    (tmp_path / "widget.ntg").write_text(
        'Widget:(lang, count=2)\n'
        "section:\n"
        '    p: "Hello {lang}"\n'
        '    callFunc:badge(label="new")\n'
        "\n"
        "def badge(label):\n"
        '    strong: "{label}"\n',
        encoding="utf-8",
    )

    NTG(tmp_path / "main.py", verbose=False)
    generated = (tmp_path / "widget.py").read_text(encoding="utf-8")
    assert "def widget(view, lang, count=2):" in generated
    assert "from nexelpy import Plugin" not in generated

    token = set_request(_make_request(tmp_path))
    try:
        module = _import(tmp_path / "widget.py", "ntg_itest_widget")
        view = View(str(tmp_path / "widget.py"))
        returned = module.widget(view, lang="en")
        html = view.elementsContainer.build_tag
    finally:
        reset_request(token)
        sys.modules.pop("ntg_itest_widget", None)

    assert returned is view
    assert "<section><p>Hello en</p><strong>new</strong></section>" in html
