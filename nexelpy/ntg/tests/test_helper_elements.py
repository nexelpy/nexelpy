import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock

from starlette.requests import Request

from nexelpy import View
from nexelpy.mediator.request_proxy.request_object import (
    reset_request,
    set_request,
)
from ntg.codegen import generate
from ntg.parser import ElementRef, FuncDef, Tag, WidgetBlock, parse


SOURCE = '''\
def ntg_widg():
    h1:"this is h1"
    DIV=div:(Class="card",id="mydiv")
    span:"this is span not in #mydiv"
    DIV2=div:(Class="card",id="mydiv2")
    return DIV,DIV2

ntg_widg():
    DIV:
        p: "this is p with #mydiv parent"
    DIV2:
        p: "this is p with #mydiv parent2"
'''


def test_parser_marks_assigned_tags_and_returned_element_refs():
    nodes = parse(SOURCE)

    func = nodes[0]
    assert isinstance(func, FuncDef)
    assigned = [node for node in func.children if isinstance(node, Tag) and node.assign]
    assert [(node.assign, node.name) for node in assigned] == [
        ("DIV", "div"),
        ("DIV2", "div"),
    ]

    block = nodes[1]
    assert isinstance(block, WidgetBlock)
    assert block.returns == ["DIV", "DIV2"]
    assert [node.name for node in block.children] == ["DIV", "DIV2"]
    assert all(isinstance(node, ElementRef) for node in block.children)


def test_codegen_unpacks_helper_returns_and_attaches_children():
    result = generate(parse(SOURCE), "page")

    assert "def ntg_widg(__nexel__):" in result
    assert 'DIV = __nexel__.div(Class="card",id="mydiv")' in result
    assert "return DIV,DIV2" in result
    assert "DIV, DIV2 = ntg_widg(__nexel__=x)" in result
    assert "with DIV:" in result
    assert 'x.p("this is p with #mydiv parent")' in result
    assert "with DIV2:" in result
    assert 'x.p("this is p with #mydiv parent2")' in result


def test_assigned_tag_with_children_uses_context_manager():
    result = generate(
        parse(
            "def card():\n"
            '    BOX=div:(Class="card"):\n'
            "        p: inside\n"
            "    return BOX\n"
        ),
        "page",
    )

    assert 'with __nexel__.div(Class="card") as BOX:' in result
    assert '__nexel__.p("inside")' in result


def test_multiline_assignment_attributes_are_joined():
    result = generate(
        parse(
            "def card():\n"
            "    BOX=div:(Class=\"card\",\n"
            "        id=\"box\")\n"
            "    return BOX\n"
        ),
        "page",
    )

    assert 'BOX = __nexel__.div(Class="card", id="box")' in result


def test_single_return_widget_block_wraps_direct_children():
    result = generate(
        parse(
            "def d1():\n"
            "    section:\n"
            '        h2:"how to install nexelpy"\n'
            "        PRE=pre:\n"
            "    return PRE\n"
            "\n"
            "d1():\n"
            '    code:"pip install nexelpy"\n'
        ),
        "newtest",
    )

    assert "with d1(__nexel__=x):" in result
    assert "PRE = d1" not in result
    assert '        x.code("pip install nexelpy")' in result


def test_single_return_widget_call_without_children_is_a_leaf():
    result = generate(
        parse(
            "def d1():\n"
            "    BOX=section:\n"
            '        h2:"hi"\n'
            "    return BOX\n"
            "\n"
            "d1()\n"
        ),
        "page",
    )

    assert "    d1(__nexel__=x)" in result
    assert "with d1" not in result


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


def test_helper_elements_render_children_in_original_dom_position(tmp_path):
    generated = generate(parse(SOURCE), "page")
    module_path = tmp_path / "page.py"
    module_path.write_text(generated, encoding="utf-8")

    token = set_request(_make_request(tmp_path))
    try:
        module = _import(module_path, "ntg_helper_elements_page")
        view = View(str(module_path))
        module.page(view)
        html = view.elementsContainer.build_tag
    finally:
        reset_request(token)
        sys.modules.pop("ntg_helper_elements_page", None)

    assert (
        "<h1>this is h1</h1>"
        "<div class='card' id='mydiv'><p>this is p with #mydiv parent</p></div>"
        "<span>this is span not in #mydiv</span>"
        "<div class='card' id='mydiv2'>"
        "<p>this is p with #mydiv parent2</p></div>"
    ) in html
