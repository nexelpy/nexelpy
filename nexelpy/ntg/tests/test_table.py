from ntg.codegen import generate
from ntg.parser import parse


def compile_ntg(text, name="page"):
    return generate(parse(text), name)


def test_table_th_tb_shorthand():
    source = (
        "table:\n"
        '    th:"id | name | age"\n'
        '    tb:"""\n'
        "        1 | alex | 23 |\n"
        "        2 | sara | 34 |\n"
        '    """\n'
    )
    result = compile_ntg(source)
    assert "with x.table():" in result
    assert "with x.thead():" in result
    assert "with x.tbody():" in result
    assert result.count("with x.tr():") == 3
    assert 'x.th("id")' in result
    assert 'x.th("name")' in result
    assert 'x.th("age")' in result
    assert 'x.td("1")' in result
    assert 'x.td("alex")' in result
    assert 'x.td("23")' in result
    assert 'x.td("2")' in result
    assert 'x.td("sara")' in result
    assert 'x.td("34")' in result


def test_table_head_body_aliases():
    source = (
        "table:\n"
        '    head:"id | name"\n'
        '    body:"""\n'
        "        a | b |\n"
        "        c | d |\n"
        '    """\n'
    )
    result = compile_ntg(source)
    assert "with x.thead():" in result
    assert "with x.tbody():" in result
    assert 'x.th("id")' in result
    assert 'x.td("a")' in result
    assert 'x.td("d")' in result


def test_table_middle_empty_cell_is_kept():
    source = (
        "table:\n"
        '    tb:"a | | c"\n'
    )
    result = compile_ntg(source)
    assert 'x.td("a")' in result
    assert 'x.td("")' in result
    assert 'x.td("c")' in result


def test_table_cells_support_interpolation():
    source = (
        "table:\n"
        '    head:"{title} | value"\n'
    )
    result = compile_ntg(source)
    assert 'x.th(f"{title}")' in result
    assert 'x.th("value")' in result


def test_th_outside_table_remains_a_normal_tag():
    result = compile_ntg('th:"cell"\n')
    assert 'x.th("cell")' in result
    assert "x.thead" not in result
