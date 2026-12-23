import runpy

from ntg.codegen import generate
from ntg.parser import SearchDirective, Tag, parse
from ntg.plugin import NTG
from ntg.search import collect_search_entries, render_search_index


SOURCE = '''\
widget()
search:"/doc"

section:(Class="bg=red"):[nexel,nexelpy,view,plugin]
    h2:"this is h1"

section:(Class="bg=blue"):{tags:[*]}
    h2:"this is content"
'''


def test_parser_reads_search_directive_and_inline_terms():
    nodes = parse(SOURCE)

    directive = next(node for node in nodes if isinstance(node, SearchDirective))
    assert directive.url == "/doc"
    manual, auto = [node for node in nodes if isinstance(node, Tag)][1:]
    assert isinstance(manual, Tag)
    assert manual.search.terms == ["nexel", "nexelpy", "view", "plugin"]
    assert manual.search.tags == []
    assert auto.search.tags == ["*"]
    assert auto.search.terms == []


def test_collects_manual_and_auto_entries_and_injects_ids():
    nodes = parse(SOURCE)
    entries = collect_search_entries(nodes, "/tmp/page.ntg")

    assert [entry["source"] for entry in entries] == ["manual", "auto"]
    assert entries[0]["terms"] == ["nexel", "nexelpy", "view", "plugin"]
    assert entries[1]["text"] == "this is content"
    assert entries[0]["href"] == f"/doc#{entries[0]['id']}"
    assert entries[1]["href"] == f"/doc#{entries[1]['id']}"
    first_base, first_number = entries[0]["id"].rsplit("-", 1)
    second_base, second_number = entries[1]["id"].rsplit("-", 1)
    assert first_base == second_base
    assert (first_number, second_number) == ("1", "2")

    generated = generate(nodes, "page")
    assert f'id="{entries[0]["id"]}"' in generated
    assert f'id="{entries[1]["id"]}"' in generated
    assert "x.search" not in generated


def test_explicit_id_is_reused_and_not_duplicated():
    nodes = parse(
        'search:"/docs"\n'
        'section:(id="intro", Class="bg=red"):[intro, start]\n'
    )
    entries = collect_search_entries(nodes, "/tmp/page.ntg")

    assert entries[0]["id"] == "intro"
    assert entries[0]["href"] == "/docs#intro"
    generated = generate(nodes, "page")
    assert 'x.section(id="intro", Class="bg=red")' in generated
    assert generated.count('id="intro"') == 1


def test_generated_ids_are_deterministic_and_file_sensitive():
    first = collect_search_entries(parse(SOURCE), "/tmp/a/page.ntg")
    second = collect_search_entries(parse(SOURCE), "/tmp/a/page.ntg")
    other = collect_search_entries(parse(SOURCE), "/tmp/a/other.ntg")

    assert [entry["id"] for entry in first] == [
        entry["id"] for entry in second
    ]
    assert first[0]["id"] != other[0]["id"]


def test_search_works_inside_helper_functions():
    nodes = parse(
        'search:"/doc"\n'
        "\n"
        "def card(title):\n"
        '    section:(Class="bg=red"):[card, box]\n'
        '        h2:"{title}"\n'
        '    section:(Class="bg=blue"):{tags:[p]}\n'
        '        h2:"{title}"\n'
        "        p: static helper text\n"
        "\n"
        'card("Title")\n'
    )
    entries = collect_search_entries(nodes, "/tmp/page.ntg")

    assert entries[0]["terms"] == ["card", "box"]
    assert entries[1]["source"] == "auto"
    assert entries[1]["text"] == "static helper text"
    assert entries[0]["id"].endswith("-1")
    assert entries[1]["id"].endswith("-2")


def test_tags_filter_auto_text_and_can_combine_with_keywords():
    nodes = parse(
        'search:"/doc"\n'
        'section:(Class="bg=red"):{keywords:[manual, mixed], tags:[h2, h3]}\n'
        '    h2:"Heading one"\n'
        '    p:"Ignored paragraph"\n'
        '    h3:"Heading two"\n'
    )
    entries = collect_search_entries(nodes, "/tmp/page.ntg")

    assert entries[0]["source"] == "mixed"
    assert entries[0]["terms"] == ["manual", "mixed"]
    assert entries[0]["text"] == "Heading one Heading two"


def test_auto_is_no_longer_a_special_keyword():
    nodes = parse(
        'search:"/doc"\n'
        "section:[auto]\n"
    )
    entries = collect_search_entries(nodes, "/tmp/page.ntg")

    assert entries[0]["source"] == "manual"
    assert entries[0]["terms"] == ["auto"]


def test_search_spec_can_be_followed_by_tag_text():
    nodes = parse(
        'search:"/doc"\n'
        'h1:(id="hh"):{keywords:[this,is,h1]}:"this is h1"\n'
        'h2:[heading, text]:"Heading with list search"\n'
    )
    entries = collect_search_entries(nodes, "/tmp/page.ntg")

    assert nodes[1].text == "this is h1"
    assert nodes[1].search.terms == ["this", "is", "h1"]
    assert nodes[2].text == "Heading with list search"
    assert nodes[2].search.terms == ["heading", "text"]
    assert entries[0]["id"] == "hh"
    assert entries[0]["terms"] == ["this", "is", "h1"]

    generated = generate(nodes, "page")
    assert 'x.h1("this is h1", id="hh")' in generated
    assert (
        f'x.h2("Heading with list search", id="{entries[1]["id"]}")'
        in generated
    )


def test_ntg_build_writes_search_index_next_to_runner(tmp_path):
    (tmp_path / ".nexelpy").touch()
    (tmp_path / "main.py").write_text(
        "from nexelpy import NTG\nNTG(__file__)\n", encoding="utf-8"
    )
    (tmp_path / "page.ntg").write_text(SOURCE, encoding="utf-8")

    NTG(tmp_path / "main.py", verbose=False)

    index_path = tmp_path / "ntg_search.py"
    assert index_path.exists()
    data = runpy.run_path(str(index_path))
    entries = data["SEARCH_INDEX"]["/doc"]
    assert [entry["source"] for entry in entries] == ["manual", "auto"]
    assert entries[1]["text"] == "this is content"

    generated = (tmp_path / "page.py").read_text(encoding="utf-8")
    assert "x.search" not in generated
    assert f'id="{entries[0]["id"]}"' in generated


def test_render_search_index_is_python_and_stable():
    entries = collect_search_entries(parse(SOURCE), "/tmp/page.ntg")
    first = render_search_index(entries)
    second = render_search_index(entries)

    assert first == second
    assert first.startswith("# Auto-generated by NTG.")
    assert "SEARCH_INDEX = {'/doc':" in first


def test_search_spec_inside_helper_with_parameter_is_not_text():
    source = (
        'search:"/doc"\n'
        "def d1(id):\n"
        "    section:{tags:[h2]}\n"
        '        h2:"how to install nexelpy"\n'
        "    return PRE\n"
        "\n"
        'd1(id="x")\n'
    )
    nodes = parse(source, path="/tmp/page.ntg")
    entries = collect_search_entries(nodes, "/tmp/page.ntg")
    generated = generate(nodes, "page")

    assert 'f"{tags' not in generated
    assert 'section(id=_ntg_id("' in generated
    assert entries[0]["source"] == "auto"
    assert entries[0]["text"] == "how to install nexelpy"
    assert entries[0]["id"].endswith("-1")


def test_helper_search_ids_are_unique_per_call():
    source = (
        'search:"/doc"\n'
        "def d1():\n"
        '    BOX=section(Class="bg=red"){tags:"h2"}:\n'
        '        h2:"how to install nexelpy"\n'
        "    return BOX\n"
        "\n"
        "d1():\n"
        '    code:"pip install nexelpy"\n'
        "\n"
        "d1():\n"
        '    code:"pip install nexelpy"\n'
    )
    nodes = parse(source, path="/tmp/page.ntg")
    entries = collect_search_entries(nodes, "/tmp/page.ntg")
    generated = generate(nodes, "page")

    assert len(entries) == 2
    assert entries[0]["id"] != entries[1]["id"]
    assert entries[0]["id"].endswith("-1")
    assert entries[1]["id"].endswith("-2")
    assert 'id=_ntg_id("' in generated
    assert "def _ntg_id(base):" in generated


def test_search_spec_after_attrs_with_string_values():
    source = (
        'search:"/doc"\n'
        'section(Class="bg=red"){tags:"h2 h3",keyword:"one two"}:\n'
        '    h2:"Heading"\n'
        '    h3:"Subheading"\n'
    )
    nodes = parse(source, path="/tmp/page.ntg")
    assert nodes[1].attrs == 'Class="bg=red"'
    assert nodes[1].search.tags == ["h2", "h3"]
    assert nodes[1].search.terms == ["one", "two"]

    entries = collect_search_entries(nodes, "/tmp/page.ntg")
    generated = generate(nodes, "page")

    assert entries[0]["source"] == "mixed"
    assert entries[0]["text"] == "Heading Subheading"
    assert 'x.section(Class="bg=red", id="' in generated


def test_search_tags_matching_own_tag_collects_all_text():
    source = (
        'search:"/doc"\n'
        'section(){tags:"section"}:\n'
        '    h2:"Hello"\n'
        '    p:"World"\n'
    )
    nodes = parse(source, path="/tmp/page.ntg")
    entries = collect_search_entries(nodes, "/tmp/page.ntg")

    assert entries[0]["source"] == "auto"
    assert entries[0]["text"] == "Hello World"
