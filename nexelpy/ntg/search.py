from __future__ import annotations

import ast
import base64
import hashlib
import pprint
from pathlib import Path

from .parser import (
    ElementRef,
    FuncDef,
    Node,
    RawLine,
    SearchDirective,
    Tag,
    WidgetCall,
    WidgetBlock,
)

SEARCH_FILENAME = "ntg_search.py"


def search_path_for(path) -> Path:
    return Path(path).resolve().parent / SEARCH_FILENAME


def _find_search_url(nodes: list[Node]) -> str | None:
    for node in nodes:
        if isinstance(node, SearchDirective):
            return node.url
        if isinstance(node, (FuncDef, RawLine, WidgetBlock, ElementRef)):
            found = _find_search_url(node.children)
            if found is not None:
                return found
    return None


def _extract_id(attrs: str | None) -> tuple[bool, str | None]:
    """Return (has_id_keyword, static_id_value_or_None)."""
    if not attrs or not attrs.strip():
        return False, None
    try:
        tree = ast.parse(f"f({attrs})", mode="eval")
    except SyntaxError:
        return False, None
    call = tree.body
    if not isinstance(call, ast.Call):
        return False, None
    for keyword in call.keywords:
        if keyword.arg != "id":
            continue
        if isinstance(keyword.value, ast.Constant) and isinstance(
            keyword.value.value, str
        ):
            return True, keyword.value.value
        return True, None
    return False, None


def _append_id_attr(attrs: str | None, element_id: str) -> str:
    if attrs is None or not attrs.strip():
        return f'id="{element_id}"'
    stripped = attrs.rstrip()
    if stripped.endswith(","):
        return f'{stripped} id="{element_id}"'
    return f'{stripped}, id="{element_id}"'


def _append_id_expr(attrs: str | None, expr: str) -> str:
    if attrs is None or not attrs.strip():
        return f"id={expr}"
    stripped = attrs.rstrip()
    if stripped.endswith(","):
        return f"{stripped} id={expr}"
    return f"{stripped}, id={expr}"


def _make_search_base(url: str, path) -> str:
    """Build one stable token from the page URL and file name."""
    seed = f"{url}|{Path(path).name}"
    digest = hashlib.blake2s(seed.encode("utf-8"), digest_size=5).digest()
    return base64.b32encode(digest).decode("ascii").lower().rstrip("=")[:6]


def _href(url: str, element_id: str) -> str:
    return f"{url.rstrip('#')}#{element_id}"


def _static_text(node: Node) -> list[str]:
    parts: list[str] = []
    if isinstance(node, Tag):
        if node.text and "{" not in node.text:
            text = node.text.strip()
            if text:
                parts.append(text)
        for child in node.children:
            parts.extend(_static_text(child))
    elif isinstance(node, (FuncDef, RawLine, WidgetBlock, ElementRef)):
        for child in node.children:
            parts.extend(_static_text(child))
    return parts


def _filtered_text(node: Node, tags: list[str]) -> str:
    if "*" in tags:
        return " ".join(_static_text(node))

    parts: list[str] = []

    def walk(current: Node):
        if isinstance(current, Tag):
            if current.name.lower() in tags:
                parts.extend(_static_text(current))
                return
            for child in current.children:
                walk(child)
        elif isinstance(current, (FuncDef, RawLine, WidgetBlock, ElementRef)):
            for child in current.children:
                walk(child)

    walk(node)
    return " ".join(parts)


def _calls_any(children: list[Node], names: set[str]) -> bool:
    for node in children:
        if isinstance(node, (WidgetCall, WidgetBlock)) and node.name in names:
            return True
        if isinstance(node, FuncDef):
            if _calls_any(node.children, names):
                return True
        elif _calls_any(getattr(node, "children", []), names):
            return True
    return False


def collect_search_entries(nodes: list[Node], path) -> list[dict]:
    """Collect inline search metadata and inject missing element IDs."""
    url = _find_search_url(nodes)
    if not url:
        return []

    entries: list[dict] = []
    used_ids: set[str] = set()
    base_token = _make_search_base(url, path)
    counter = 0
    helper_nodes: dict[str, FuncDef] = {}
    tag_templates: dict[int, dict] = {}
    helper_has_search: set[str] = set()

    def walk(children: list[Node], helper: str | None = None):
        nonlocal counter
        for node in children:
            if isinstance(node, Tag):
                if node.search is not None:
                    terms = list(node.search.terms)
                    tags = list(node.search.tags)
                    text = ""
                    if tags:
                        text = _filtered_text(node, tags)
                    if terms or text:
                        has_id, explicit_id = _extract_id(node.attrs)
                        if not (has_id and explicit_id is None):
                            source = (
                                "mixed"
                                if tags and terms
                                else "auto"
                                if tags
                                else "manual"
                            )
                            if explicit_id is not None:
                                element_id = explicit_id
                                used_ids.add(element_id)
                                entry = {
                                    "url": url,
                                    "id": element_id,
                                    "href": _href(url, element_id),
                                    "tag": node.name,
                                    "source": source,
                                }
                                if terms:
                                    entry["terms"] = terms
                                if text:
                                    entry["text"] = text
                                entries.append(entry)
                            elif helper is not None:
                                node.attrs = _append_id_expr(
                                    node.attrs,
                                    f'_ntg_id("{base_token}")',
                                )
                                tag_templates[id(node)] = {
                                    "tag": node.name,
                                    "source": source,
                                    "terms": terms,
                                    "text": text,
                                }
                                helper_has_search.add(helper)
                            else:
                                while True:
                                    counter += 1
                                    element_id = f"{base_token}-{counter}"
                                    if element_id not in used_ids:
                                        break
                                used_ids.add(element_id)
                                node.attrs = _append_id_attr(
                                    node.attrs, element_id
                                )
                                entry = {
                                    "url": url,
                                    "id": element_id,
                                    "href": _href(url, element_id),
                                    "tag": node.name,
                                    "source": source,
                                }
                                if terms:
                                    entry["terms"] = terms
                                if text:
                                    entry["text"] = text
                                entries.append(entry)
                walk(node.children, helper)
            elif isinstance(node, FuncDef):
                helper_nodes[node.name] = node
                walk(node.children, node.name)
            elif isinstance(node, (RawLine, WidgetBlock, ElementRef)):
                walk(node.children, helper)

    walk(nodes)

    # Helpers that call a searchable helper also participate in simulation.
    changed = True
    while changed:
        changed = False
        for name, helper_def in helper_nodes.items():
            if name in helper_has_search:
                continue
            if _calls_any(helper_def.children, helper_has_search):
                helper_has_search.add(name)
                changed = True

    directive = next(
        (node for node in nodes if isinstance(node, SearchDirective)), None
    )
    if directive is not None:
        directive.id_base = base_token
        directive.id_start = counter

    def add_template_entry(template: dict):
        nonlocal counter
        counter += 1
        element_id = f"{base_token}-{counter}"
        if element_id in used_ids:
            return
        used_ids.add(element_id)
        entry = {
            "url": url,
            "id": element_id,
            "href": _href(url, element_id),
            "tag": template["tag"],
            "source": template["source"],
        }
        if template["terms"]:
            entry["terms"] = template["terms"]
        if template["text"]:
            entry["text"] = template["text"]
        entries.append(entry)

    def simulate(children: list[Node]):
        for node in children:
            if isinstance(node, Tag):
                template = tag_templates.get(id(node))
                if template is not None:
                    add_template_entry(template)
                simulate(node.children)
            elif isinstance(node, (WidgetCall, WidgetBlock)):
                if node.name in helper_has_search:
                    helper_def = helper_nodes.get(node.name)
                    if helper_def is not None:
                        simulate(helper_def.children)
                simulate(getattr(node, "children", []))
            elif isinstance(node, (RawLine, ElementRef)):
                simulate(node.children)

    simulate(nodes)
    return entries


def render_search_index(entries: list[dict]) -> str:
    grouped: dict[str, list[dict]] = {}
    for entry in entries:
        item = {key: value for key, value in entry.items() if key != "url"}
        grouped.setdefault(entry["url"], []).append(item)
    ordered = {url: grouped[url] for url in sorted(grouped)}
    body = pprint.pformat(ordered, width=88, sort_dicts=False)
    return (
        "# Auto-generated by NTG. Do not edit.\n\n"
        f"SEARCH_INDEX = {body}\n"
    )


def write_search_index(file, entries: list[dict]) -> Path | None:
    if not entries:
        return None
    target = search_path_for(file)
    content = render_search_index(entries)
    try:
        current = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        current = None
    if current != content:
        target.write_text(content, encoding="utf-8")
        return target
    return None
