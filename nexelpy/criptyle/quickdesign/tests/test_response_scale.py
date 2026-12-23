"""Tests for the ``response-scale`` responsive scaling control."""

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


def rule(token, scale=False):
    return build_rule(token, scale=scale) or ""


class ResponseScaleRuleTests(unittest.TestCase):
    def test_max_variants_order_largest_first(self):
        out = rule(
            "response-scale=max-sm:0.7|max-md:0.85|max-lg:1|max-ws:1.25"
        )
        self.assertIn("--qd-scale:0.7", out)
        self.assertIn("--qd-scale:1.25", out)
        self.assertLess(out.index("max-width:1280px"), out.index("max-width:1024px"))
        self.assertLess(out.index("max-width:1024px"), out.index("max-width:768px"))
        self.assertLess(out.index("max-width:768px"), out.index("max-width:640px"))

    def test_min_variants_order_smallest_first(self):
        out = rule("response-scale=sm:0.7|md:0.85|lg:1")
        self.assertLess(out.index("min-width:640px"), out.index("min-width:768px"))
        self.assertLess(out.index("min-width:768px"), out.index("min-width:1024px"))

    def test_at_variants_exact_bands(self):
        out = rule(
            "response-scale=at-sm:0.6|at-md:0.7|at-lg:0.7|at-ws:0.9|at-ul:1"
        )
        self.assertIn("(min-width:640px) and (max-width:767.98px)", out)
        self.assertIn("(min-width:768px) and (max-width:1023.98px)", out)
        self.assertIn("--qd-scale:0.6", out)
        self.assertIn("--qd-scale:1", out)
        self.assertLess(out.index("min-width:640px"), out.index("min-width:768px"))
        self.assertLess(out.index("min-width:768px"), out.index("min-width:1024px"))

    def test_at_variants_with_base(self):
        out = rule("response-scale=0.6|at-md:0.8")
        self.assertTrue(out.startswith(".response-scale"))
        self.assertIn("--qd-scale:0.6", out)
        self.assertIn("(min-width:768px) and (max-width:1023.98px)", out)
        self.assertIn("--qd-scale:0.8", out)

    def test_base_value_plus_media(self):
        out = rule("response-scale=0.9|max-md:0.8")
        self.assertTrue(out.startswith(".response-scale"))
        self.assertIn("--qd-scale:0.9", out)
        self.assertIn("@media (max-width:768px)", out)
        self.assertIn("--qd-scale:0.8", out)

    def test_invalid_parts_are_rejected(self):
        self.assertEqual(rule("response-scale=bogus:0.5"), "")
        self.assertEqual(rule("response-scale=max-zz:0.5"), "")
        self.assertEqual(rule("response-scale=at-zz:0.5"), "")
        self.assertEqual(rule("response-scale=1rem"), "")
        self.assertEqual(rule("response-scale="), "")


class ScaleValueTests(unittest.TestCase):
    def test_disabled_by_default_keeps_plain_values(self):
        self.assertIn("width:40px", rule("w=40px"))
        self.assertNotIn("calc(", rule("w=40px"))

    def test_scalable_units_wrap_in_calc(self):
        for token, prop in (
            ("w=40px", "width:calc(40px * var(--qd-scale,1))"),
            ("min-w=4rem", "min-width:calc(4rem * var(--qd-scale,1))"),
            ("max-w=40px", "max-width:calc(40px * var(--qd-scale,1))"),
            ("gap=1rem", "gap:calc(1rem * var(--qd-scale,1))"),
            ("br=0.5rem", "border-radius:calc(0.5rem * var(--qd-scale,1))"),
        ):
            self.assertIn(prop, rule(token, scale=True), token)

    def test_percent_viewport_and_em_are_not_scaled(self):
        for token, expected in (
            ("w=100%", "width:100%"),
            ("w=50vw", "width:50vw"),
            ("p=2em", "padding:2em"),
            ("w=auto", "width:auto"),
        ):
            out = rule(token, scale=True)
            self.assertIn(expected, out, token)
            self.assertNotIn("calc(", out, token)

    def test_multi_value_sizes_scale_each_part(self):
        out = rule("p=1rem|2rem", scale=True)
        self.assertIn(
            "padding:calc(1rem * var(--qd-scale,1)) "
            "calc(2rem * var(--qd-scale,1))",
            out,
        )

    def test_calc_scales_only_scalable_tokens(self):
        out = rule("w=calc(100%_-_2rem)", scale=True)
        self.assertIn(
            "width:calc(100% - calc(2rem * var(--qd-scale,1)))",
            out,
        )
        self.assertNotIn("calc(100% *", out)

    def test_clamp_scales_only_scalable_tokens(self):
        out = rule("w=clamp(1rem,2vw,2rem)", scale=True)
        self.assertIn("calc(1rem * var(--qd-scale,1))", out)
        self.assertIn("calc(2rem * var(--qd-scale,1))", out)
        self.assertIn("2vw", out)

    def test_components_scale_their_base_sizes(self):
        self.assertIn(
            "font-size:calc(1rem * var(--qd-scale,1))",
            rule("btn=blue-6", scale=True),
        )
        self.assertIn(
            "--qd-neu-d:calc(3px * var(--qd-scale,1))",
            rule("neu=3", scale=True),
        )
        self.assertIn(
            "backdrop-filter:blur(calc(1.75px * var(--qd-scale,1)))",
            rule("glass=5", scale=True),
        )
        self.assertIn(
            "width:calc(30px * var(--qd-scale,1))",
            rule("svg-size=30px", scale=True),
        )
        self.assertIn(
            "width:calc(3rem * var(--qd-scale,1))",
            rule("circle=3rem", scale=True),
        )

    def test_non_length_utilities_are_untouched(self):
        self.assertIn(
            "font-family:DejaVu Sans, sans-serif",
            rule("t-font=DejaVu_Sans;sans-serif", scale=True),
        )
        self.assertIn("line-height:1.5", rule("t-leading=1.5", scale=True))
        self.assertIn("opacity:0.5", rule("opacity=0.5", scale=True))


class GenerateCssScaleTests(unittest.TestCase):
    def test_scale_activates_only_when_response_scale_present(self):
        plain = generate_css(split_classes("w=40px gap=1rem"))
        self.assertIn("width:40px", "".join(plain))
        self.assertNotIn("--qd-scale", "".join(plain))

        scaled = generate_css(
            split_classes("response-scale=max-md:0.85 w=40px gap=1rem")
        )
        joined = "".join(scaled)
        self.assertIn("--qd-scale:0.85", joined)
        self.assertIn("width:calc(40px * var(--qd-scale,1))", joined)
        self.assertIn("gap:calc(1rem * var(--qd-scale,1))", joined)

    def test_quickdesign_pipeline_activates_scale(self):
        root = Path(tempfile.mkdtemp())
        (root / ".nexelpy").write_text("")
        view = root / "views.py"
        view.write_text(
            'x.div(Class="response-scale=max-md:0.85 w=40px")\n',
            encoding="utf-8",
        )
        css = Quickdesign(view).css
        self.assertIn("--qd-scale:0.85", css)
        self.assertIn("width:calc(40px * var(--qd-scale,1))", css)


class NoScaleTests(unittest.TestCase):
    def test_no_rs_resets_scale_variable(self):
        self.assertIn("--qd-scale:1", rule("no-rs=*"))
        self.assertIn("--qd-scale:1", rule("no-rs=all"))
        self.assertIn("--qd-scale:1", rule("no-rs=1"))

    def test_no_rs_combines_with_breakpoints(self):
        out = rule("md:no-rs=*")
        self.assertIn("@media (min-width:768px)", out)
        self.assertIn("--qd-scale:1", out)
        out = rule("max-md:no-rs=*")
        self.assertIn("@media (max-width:768px)", out)
        self.assertIn("--qd-scale:1", out)

    def test_no_rs_rejects_unknown_values(self):
        self.assertEqual(rule("no-rs=w"), "")

    def test_no_rs_present_with_response_scale(self):
        joined = "".join(
            generate_css(
                split_classes(
                    "response-scale=max-md:0.85 w=60px no-rs=*"
                )
            )
        )
        self.assertIn("--qd-scale:0.85", joined)
        self.assertIn("--qd-scale:1", joined)
        self.assertIn("width:calc(60px * var(--qd-scale,1))", joined)


if __name__ == "__main__":
    unittest.main()
