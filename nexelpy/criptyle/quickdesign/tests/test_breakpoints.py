"""Tests for exact ``at-<bp>`` bands and deterministic media ordering."""

import tempfile
import unittest
from pathlib import Path

try:
    from quickdesign import Quickdesign
    from quickdesign.converter import (
        build_rule,
        generate_css,
        split_classes,
    )
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign import Quickdesign
    from nexelpy.criptyle.quickdesign.converter import (
        build_rule,
        generate_css,
        split_classes,
    )


def rule(token):
    return build_rule(token) or ""


def joined(tokens):
    return "".join(generate_css(split_classes(tokens)))


class AtBandTests(unittest.TestCase):
    def test_canonical_bands(self):
        expected = {
            "sm": "(min-width:640px) and (max-width:767.98px)",
            "md": "(min-width:768px) and (max-width:1023.98px)",
            "lg": "(min-width:1024px) and (max-width:1279.98px)",
            "ws": "(min-width:1280px) and (max-width:1535.98px)",
            "ul": "(min-width:1536px) and (max-width:1919.98px)",
            "uw": "(min-width:1920px)",
        }
        for name, media in expected.items():
            out = rule(f"at-{name}:d=block")
            self.assertIn(f"@media {media}", out, name)

    def test_legacy_aliases_are_removed(self):
        for token in ("at-xl:d=block", "at-2k:d=block", "at-4k:d=block"):
            self.assertEqual(rule(token), "")

    def test_unknown_band_is_rejected(self):
        self.assertEqual(rule("at-zz:d=block"), "")

    def test_at_band_combines_with_pseudo(self):
        out = rule("at-sm:hover:bg=red-5")
        self.assertIn("(min-width:640px) and (max-width:767.98px)", out)
        self.assertIn(":hover", out)


class MediaOrderTests(unittest.TestCase):
    def test_base_rules_come_before_media_regardless_of_source_order(self):
        for source in ("sm:d=block d=none", "d=none sm:d=block"):
            out = joined(source)
            self.assertLess(out.index(".d\\=none"), out.index("@media"), source)

    def test_at_band_base_rule_comes_before_media(self):
        out = joined("at-sm:d=block d=none")
        self.assertLess(out.index(".d\\=none"), out.index("@media"))

    def test_min_width_sorted_ascending(self):
        out = joined("lg:bg=red-5 sm:bg=blue-5 md:bg=green-5")
        self.assertLess(out.index("min-width:640px"), out.index("min-width:768px"))
        self.assertLess(out.index("min-width:768px"), out.index("min-width:1024px"))

    def test_max_width_sorted_descending(self):
        out = joined("max-sm:bg=blue-5 max-lg:bg=red-5 max-md:bg=green-5")
        self.assertLess(out.index("max-width:1024px"), out.index("max-width:768px"))
        self.assertLess(out.index("max-width:768px"), out.index("max-width:640px"))

    def test_at_bands_sorted_ascending(self):
        out = joined("at-lg:bg=red-5 at-sm:bg=blue-5 at-md:bg=green-5")
        self.assertLess(out.index("min-width:640px"), out.index("min-width:768px"))
        self.assertLess(out.index("min-width:768px"), out.index("min-width:1024px"))

    def test_other_media_comes_after_breakpoints(self):
        out = joined("print:bg=red-5 sm:bg=blue-5")
        self.assertLess(out.index("@media (min-width:640px)"), out.index("@media print"))

    def test_quickdesign_pipeline_orders_media(self):
        root = Path(tempfile.mkdtemp())
        (root / ".nexelpy").write_text("")
        view = root / "views.py"
        view.write_text(
            'x.div(Class="sm:d=block d=none md:d=block")\n',
            encoding="utf-8",
        )
        css = Quickdesign(view).css
        self.assertLess(css.index(".d\\=none"), css.index("@media"))
        self.assertLess(
            css.index("min-width:640px"), css.index("min-width:768px")
        )


if __name__ == "__main__":
    unittest.main()
