"""Coverage for the remaining modules: converter branches, pipeline, tokens,
paths, scanner, generator, grid and the QuickDesign entry point."""

import tempfile
import unittest
from pathlib import Path

try:
    import quickdesign
    from quickdesign.converter import _inject_content, resolve_body
    from quickdesign.generator import build_css as generator_build_css
    from quickdesign.maps.grid import column_body, grid_preset_body
    from quickdesign.maps.utilities import UTILITIES
    import quickdesign.maps.utilities as utilities_module
    from quickdesign.paths import coerce_path
    from quickdesign.pipeline.renderer import render_tokens
    from quickdesign.quickdesign import QuickDesign
    from quickdesign.scanner import scan_project_with_tables, scan_source
    from quickdesign.theme import _merge_dark
    from quickdesign.tokens.macros import MacroTable
    from quickdesign.tokens.variables import VariableTable
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle import quickdesign
    from nexelpy.criptyle.quickdesign.converter import _inject_content, resolve_body
    from nexelpy.criptyle.quickdesign.generator import (
        build_css as generator_build_css,
    )
    from nexelpy.criptyle.quickdesign.maps.grid import (
        column_body,
        grid_preset_body,
    )
    from nexelpy.criptyle.quickdesign.maps.utilities import UTILITIES
    import nexelpy.criptyle.quickdesign.maps.utilities as utilities_module
    from nexelpy.criptyle.quickdesign.paths import coerce_path
    from nexelpy.criptyle.quickdesign.pipeline.renderer import render_tokens
    from nexelpy.criptyle.quickdesign.quickdesign import QuickDesign
    from nexelpy.criptyle.quickdesign.scanner import (
        scan_project_with_tables,
        scan_source,
    )
    from nexelpy.criptyle.quickdesign.theme import _merge_dark
    from nexelpy.criptyle.quickdesign.tokens.macros import MacroTable
    from nexelpy.criptyle.quickdesign.tokens.variables import VariableTable


class ConverterBranchTests(unittest.TestCase):
    def test_inject_content_idempotent(self):
        self.assertEqual(_inject_content('content:"";x'), 'content:"";x')
        body = ("border-gradient", 'content:"";x', "y", "z")
        self.assertEqual(_inject_content(body), body)

    def test_raw_kind(self):
        UTILITIES["_raw_test"] = ("raw", "grid-area")
        try:
            self.assertEqual(resolve_body("_raw_test", "a-b"), "grid-area:a b;")
        finally:
            del UTILITIES["_raw_test"]

    def test_gradient_kind_non_bg(self):
        UTILITIES["_grad_test"] = ("gradient", "background-image")
        try:
            out = resolve_body("_grad_test", "linear|red-5|blue-5")
            self.assertIn("background-image:linear-gradient", out)
        finally:
            del UTILITIES["_grad_test"]

    def test_unknown_kind(self):
        UTILITIES["_weird"] = ("mystery",)
        try:
            self.assertIsNone(resolve_body("_weird", "x"))
        finally:
            del UTILITIES["_weird"]


class RendererTests(unittest.TestCase):
    def _rules(self, tokens, macros=None):
        return "\n".join(
            render_tokens(tokens, VariableTable(), MacroTable(macros or {}))
        )

    def test_duplicate_rule_skipped(self):
        out = self._rules(["bg=red-5", "bg=red-5"])
        self.assertEqual(out.count(".bg\\=red-5{"), 1)

    def test_nested_macro(self):
        out = self._rules(["@@a"], {"@@a": "@@b", "@@b": "bg=red-5"})
        self.assertIn("background-color", out)

    def test_invalid_subtoken_inside_macro(self):
        out = self._rules(["@@x"], {"@@x": "notaclass bg=red-5"})
        self.assertIn("background-color", out)

    def test_recursive_macro_stops(self):
        out = self._rules(["@@loop"], {"@@loop": "@@loop"})
        # Only the theme's body rule remains; the macro expands to nothing.
        self.assertEqual(out.count("background-color"), 1)


class ThemeAndPathTests(unittest.TestCase):
    def test_merge_dark_custom_property_prefix(self):
        merged = _merge_dark({"surface": "slate-18", "--qd-bg": "slate-20"})
        self.assertEqual(merged["surface"], "slate-18")
        self.assertEqual(merged["bg"], "slate-20")

    def test_coerce_path_fallback(self):
        class Bad:
            def __fspath__(self):
                raise TypeError("nope")

        self.assertIsInstance(coerce_path(Bad()), Path)


class GridTests(unittest.TestCase):
    def test_preset_invalid(self):
        self.assertIsNone(grid_preset_body("2xabc"))
        self.assertIsNone(grid_preset_body("abc"))

    def test_column_raw(self):
        self.assertIn("width:30%", column_body("30%"))


class TokenTableTests(unittest.TestCase):
    def test_macro_table(self):
        table = MacroTable({"@@a": "bg=red-5"})
        self.assertIn("@@a", table)
        self.assertEqual(table.names(), ("@@a",))

    def test_variable_table(self):
        table = VariableTable({"@a": "1"})
        self.assertIn("a", table)
        self.assertEqual(table.get("a"), "1")
        self.assertEqual(table.get("missing", "d"), "d")

    def test_variable_recursion_guard(self):
        table = VariableTable({"@a": "@a"})
        self.assertEqual(table.substitute("@a"), "@a")

    def test_build_utilities_raw_loop(self):
        utilities_module.RAW_UTILITIES["_rawx"] = "grid-area"
        try:
            built = utilities_module.build_utilities()
            self.assertEqual(built["_rawx"], ("raw", "grid-area"))
        finally:
            del utilities_module.RAW_UTILITIES["_rawx"]


class ScannerTests(unittest.TestCase):
    def test_non_class_keyword_ignored(self):
        tokens, _m, _v, _d = scan_source("x.div(Id='a')\n")
        self.assertNotIn("Id='a'", tokens)

    def test_bad_table_type_ignored(self):
        _tokens, macros, _v, _d = scan_source("__QDmacro__ = 5\n")
        self.assertEqual(macros, {})

    def test_unreadable_file_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "bad.py").write_bytes(b"\xff\xfe\x00")
            tokens, _m, _v, _d = scan_project_with_tables(Path(tmp))
            self.assertEqual(tokens, [])


class GeneratorAndEntryTests(unittest.TestCase):
    def test_generator_build_css(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = generator_build_css(output_path="out.css", root=tmp)
            self.assertTrue(Path(out).exists())

    def test_package_level_build_css(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = quickdesign.build_css(output_path="pkg.css", root=tmp)
            self.assertTrue(Path(out).exists())

    def test_entry_missing_file_and_repr(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp, "nope.py")
            qd = QuickDesign(missing)
            self.assertIn("Quickdesign(file=", repr(qd))

    def test_entry_unreadable_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp, "main.py")
            bad.write_bytes(b"\xff\xfe")
            qd = QuickDesign(bad)
            self.assertTrue(qd.output.exists())


if __name__ == "__main__":
    unittest.main()
