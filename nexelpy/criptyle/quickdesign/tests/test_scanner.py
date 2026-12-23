"""Coverage for the AST project scanner."""

import tempfile
import unittest
from pathlib import Path

try:
    from quickdesign import scanner
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign import scanner


SOURCE = '''
__QDmacro__ = {"@@btn": "bg=red-4"}
__QDvar__ = {"@size": "12px"}
__QEdark__ = {"surface": "slate-18"}

x.div(Class="p=@size bg=surface")
x.button("go", Class="@@btn")
ignored = build(Class=dynamic)
'''


class ScannerTests(unittest.TestCase):
    def test_scan_source_collects_tokens_and_tables(self):
        tokens, macros, variables, dark = scanner.scan_source(SOURCE, "a.py")
        self.assertIn("p=@size", tokens)
        self.assertIn("bg=surface", tokens)
        self.assertIn("@@btn", tokens)
        self.assertEqual(macros["@@btn"], "bg=red-4")
        self.assertEqual(variables["@size"], "12px")
        self.assertEqual(dark["surface"], "slate-18")

    def test_scan_source_syntax_error(self):
        self.assertEqual(scanner.scan_source("def (", "bad.py"), ([], {}, {}, {}))

    def test_attribute_class_assignments(self):
        source = (
            'x.bodyTag.attribute["class"] = "bg=slate-8 t-font=Verdana"\n'
            'x.htmlTag.attribute["Class"] = "p=1rem"\n'
            'x.bodyTag.attribute["data-x"] = "ignored=1"\n'
            'x.bodyTag.attribute["class"] += " mt=1rem"\n'
        )
        tokens = scanner.extract_classes_from_source(source)
        self.assertEqual(tokens, ["bg=slate-8", "t-font=Verdana", "p=1rem"])

    def test_annassign_and_non_literal_tables(self):
        source = (
            "__QDvar__: dict = {'@a': '1px'}\n"
            "__QDmacro__ = build_table()\n"
            "__QEdark__ = [{'bg': 'slate-20'}, {'fg': 'slate-1'}]\n"
        )
        _tokens, macros, variables, dark = scanner.scan_source(source, "b.py")
        self.assertEqual(variables["@a"], "1px")
        self.assertEqual(macros, {})
        self.assertEqual(dark, {"bg": "slate-20", "fg": "slate-1"})

    def test_extract_helpers(self):
        self.assertEqual(
            scanner.extract_classes_from_source(SOURCE),
            ["p=@size", "bg=surface", "@@btn"],
        )
        macros, variables = scanner.extract_tables_from_source(SOURCE)
        self.assertEqual(macros["@@btn"], "bg=red-4")
        self.assertEqual(variables["@size"], "12px")

    def test_file_helpers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.py"
            path.write_text(SOURCE, encoding="utf-8")
            self.assertIn("bg=surface", scanner.extract_classes_from_file(path))
            macros, variables = scanner.extract_tables_from_file(path)
            self.assertEqual(macros["@@btn"], "bg=red-4")
            self.assertEqual(variables["@size"], "12px")
            missing = Path(tmp) / "missing.py"
            self.assertEqual(scanner.extract_classes_from_file(missing), [])
            self.assertEqual(scanner.extract_tables_from_file(missing), ({}, {}))

    def test_find_root_and_iter_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".nexelpy").write_text("", encoding="utf-8")
            nested = root / "pkg"
            nested.mkdir()
            (nested / "a.py").write_text("", encoding="utf-8")
            ignored = nested / "node_modules"
            ignored.mkdir()
            (ignored / "b.py").write_text("", encoding="utf-8")
            self.assertEqual(scanner.find_root(nested), root)
            files = list(scanner.iter_python_files(root, None))
            self.assertEqual([path.name for path in files], ["a.py"])

    def test_find_root_without_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(scanner.find_root(Path(tmp)))

    def test_nested_qd_directory_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text(
                'x.div(Class="p=2")\n', encoding="utf-8"
            )
            sub = root / "sub"
            sub.mkdir()
            (sub / "own.py").write_text(
                "from nexelpy import QuickDesign\n"
                "QuickDesign(__file__)\n"
                'x.div(Class="bg=red")\n',
                encoding="utf-8",
            )
            plain = root / "plain"
            plain.mkdir()
            (plain / "view.py").write_text(
                'x.div(Class="m=1")\n', encoding="utf-8"
            )

            tokens = scanner.scan_project(root)

            self.assertIn("p=2", tokens)
            self.assertIn("m=1", tokens)
            self.assertNotIn("bg=red", tokens)

    def test_scan_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text(SOURCE, encoding="utf-8")
            tokens, macros, variables, dark = scanner.scan_project_with_tables(root)
            self.assertIn("bg=surface", tokens)
            self.assertEqual(macros["@@btn"], "bg=red-4")
            self.assertEqual(variables["@size"], "12px")
            self.assertEqual(dark["surface"], "slate-18")
            self.assertEqual(scanner.scan_project(root), tokens)


if __name__ == "__main__":
    unittest.main()
