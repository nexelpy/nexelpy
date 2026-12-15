"""Tests for the Quickdesign class (variables, macros, output)."""

import tempfile
import unittest
from pathlib import Path

try:
    from quickdesign import Quickdesign
    from quickdesign.inputs import merge_tables
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign import Quickdesign
    from nexelpy.criptyle.quickdesign.inputs import merge_tables


def make_project(source: str):
    root = Path(tempfile.mkdtemp())
    (root / ".nexelpy").write_text("")
    view = root / "views.py"
    view.write_text(source, encoding="utf-8")
    return root, view


class VariableTests(unittest.TestCase):
    def test_value_substitution_keeps_selector(self):
        _, view = make_project('x.h1("Hi", Class="text=@color1")\n')
        q = Quickdesign(view, variables={"@color1": "#fff"})
        # selector uses the literal class token, value is substituted
        self.assertIn(".text\\=\\@color1{color:#fff;}", q.css)

    def test_variable_in_size(self):
        _, view = make_project('x.div(Class="p=@size1")\n')
        q = Quickdesign(view, variables={"@size1": "27px"})
        self.assertIn(".p\\=\\@size1{padding:27px;}", q.css)

    def test_variable_chain(self):
        _, view = make_project('x.div(Class="bg=@a")\n')
        q = Quickdesign(view, variables={"@a": "@b", "@b": "#123456"})
        self.assertIn("background-color:#123456", q.css)

    def test_list_of_dicts_merges(self):
        _, view = make_project('x.div(Class="bg=@a text=@b")\n')
        q = Quickdesign(
            view, variables=[{"@a": "#111"}, {"@b": "#222"}]
        )
        self.assertIn("background-color:#111", q.css)
        self.assertIn("color:#222", q.css)


class MacroTests(unittest.TestCase):
    def test_macro_becomes_one_class(self):
        _, view = make_project('x.button("go", Class="@@btn")\n')
        q = Quickdesign(
            view, macros={"@@btn": "bg=red-4 text=red-20"}
        )
        self.assertIn(".\\@\\@btn{", q.css)
        self.assertIn("background-color:rgb(", q.css)
        self.assertIn("color:rgb(", q.css)

    def test_macro_variant(self):
        _, view = make_project('x.button("go", Class="@@btn")\n')
        q = Quickdesign(
            view, macros={"@@btn": "bg=red-4 hover:bg=red-6"}
        )
        self.assertIn(".\\@\\@btn:hover{", q.css)

    def test_macro_uses_variable(self):
        _, view = make_project('x.button("go", Class="@@btn")\n')
        q = Quickdesign(
            view,
            variables={"@size1": "27px"},
            macros={"@@btn": "p=@size1"},
        )
        self.assertIn("padding:27px", q.css)

    def test_macro_expands_component(self):
        _, view = make_project('x.button("go", Class="@@btn")\n')
        q = Quickdesign(view, macros={"@@btn": "btn=red-14"})
        self.assertIn(".\\@\\@btn{", q.css)
        self.assertIn(".\\@\\@btn:hover{", q.css)

    def test_utility_after_macro_wins(self):
        _, view = make_project('x.div(Class="p=2 @@btn m=1")\n')
        q = Quickdesign(view, macros={"@@btn": "p=8px"})
        css = q.css
        # macro base rule first, utility p=2 later
        self.assertLess(css.index(".\\@\\@btn{"), css.index(".p\\=2{"))


class OutputTests(unittest.TestCase):
    def test_root_is_file_directory_not_nexelpy(self):
        root = Path(tempfile.mkdtemp())
        (root / ".nexelpy").write_text("")
        deep = root / "a" / "b"
        deep.mkdir(parents=True)
        view = deep / "view.py"
        view.write_text('x.div(Class="p=2")\n', encoding="utf-8")
        q = Quickdesign(view)
        self.assertEqual(q.root, deep)

    def test_default_output_next_to_file(self):
        root, view = make_project('x.div(Class="p=2")\n')
        q = Quickdesign(view)
        self.assertEqual(q.output, root / "quickdesign.css")
        self.assertTrue(q.output.exists())

    def test_custom_export_path(self):
        root, view = make_project('x.div(Class="p=2")\n')
        target = root / "css" / "custom.css"
        q = Quickdesign(view, target)
        self.assertEqual(q.output, target)
        self.assertTrue(target.exists())

    def test_path_like_object(self):
        root, view = make_project('x.div(Class="p=2")\n')

        class FakePathing:
            def __init__(self, value):
                self.value = value

            def __fspath__(self):
                return self.value

        target = root / "QE.css"
        q = Quickdesign(view, FakePathing(str(target)))
        self.assertEqual(q.output, target)

    def test_entry_file_is_scanned_even_if_ignored(self):
        root = Path(tempfile.mkdtemp())
        (root / ".nexelpy").write_text("")
        ignored = root / "ignored"
        ignored.mkdir()
        entry = ignored / "main.py"
        entry.write_text('x.div(Class="bg=slate-3")\n', encoding="utf-8")
        q = Quickdesign(entry, ignore_dirs=["ignored"])
        self.assertIn("background-color:rgb(", q.css)


class InputTests(unittest.TestCase):
    def test_merge_tables(self):
        self.assertEqual(
            merge_tables([{"a": 1}, {"b": 2}, {"a": 3}]),
            {"a": 3, "b": 2},
        )

    def test_merge_tables_invalid(self):
        with self.assertRaises(TypeError):
            merge_tables("nope")
        with self.assertRaises(TypeError):
            merge_tables([1, 2])


class AutoDiscoveryTests(unittest.TestCase):
    def test_discovers_vars_and_macros_from_any_file(self):
        root, view = make_project('x.h1("Hi", Class="text=@color1")\n'
                                  'x.button("go", Class="@@btn")\n')
        (root / "tokens.py").write_text(
            '__QDvar__ = {"@color1": "#fff"}\n'
            '__QDmacro__ = {"@@btn": "bg=red-4 text=red-20"}\n',
            encoding="utf-8",
        )
        q = Quickdesign(view)
        self.assertIn("color:#fff", q.css)
        self.assertIn(".\\@\\@btn{", q.css)

    def test_explicit_overrides_discovered(self):
        root, view = make_project('x.h1("Hi", Class="text=@color1")\n')
        (root / "tokens.py").write_text(
            '__QDvar__ = {"@color1": "#fff"}\n', encoding="utf-8"
        )
        q = Quickdesign(view, variables={"@color1": "#000"})
        self.assertIn("color:#000", q.css)
        self.assertNotIn("color:#fff", q.css)

    def test_discovered_list_of_dicts(self):
        root, view = make_project('x.p("x", Class="bg=@a text=@b")\n')
        (root / "tokens.py").write_text(
            '__QDvar__ = [{"@a": "#111"}, {"@b": "#222"}]\n',
            encoding="utf-8",
        )
        q = Quickdesign(view)
        self.assertIn("background-color:#111", q.css)
        self.assertIn("color:#222", q.css)

    def test_non_literal_table_is_skipped(self):
        root, view = make_project('x.p("x", Class="bg=@a")\n')
        (root / "tokens.py").write_text(
            'import os\n__QDvar__ = {"@a": os.environ.get("X")}\n',
            encoding="utf-8",
        )
        q = Quickdesign(view)
        # unresolved token is skipped, not crashed
        self.assertNotIn("background-color:#", q.css)

    def test_discovers_dark_theme_overrides(self):
        root, view = make_project('x.div(Class="bg=surface")\n')
        (root / "theme.py").write_text(
            '__QEdark__ = {"surface": "violet-18"}\n', encoding="utf-8"
        )
        q = Quickdesign(view)
        self.assertIn("--qd-surface:rgb(", q.css)
        self.assertIn("--qd-surface:rgb(42,7,81)", q.css)
        self.assertIn(':root[data-theme="dark"]', q.css)
        self.assertIn("var(--qd-surface)", q.css)

    def test_theme_rules_are_always_emitted(self):
        _, view = make_project('x.div(Class="p=2")\n')
        q = Quickdesign(view)
        self.assertIn("--qd-bg:", q.css)
        self.assertIn("color-scheme:dark", q.css)


if __name__ == "__main__":
    unittest.main()
