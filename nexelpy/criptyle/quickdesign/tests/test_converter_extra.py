"""Coverage for converter branches: escaping, important, pseudo content, etc."""

import unittest

try:
    from quickdesign.converter import (
        build_rule,
        css_escape,
        generate_css,
        is_base_component,
        utility_kind,
    )
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign.converter import (
        build_rule,
        css_escape,
        generate_css,
        is_base_component,
        utility_kind,
    )


def rule(token):
    return build_rule(token) or ""


class SizeAndNegationTests(unittest.TestCase):
    def test_screen_keywords(self):
        self.assertIn("width:100vw", rule("w=screen"))
        self.assertIn("height:100vh", rule("h=screen"))

    def test_negate_edge_values(self):
        self.assertIn("margin:-8px", rule("-m=-8px"))
        self.assertIn("margin:0", rule("-m=0"))
        self.assertIn("margin:auto", rule("-m=auto"))
        self.assertIn("margin:none", rule("-m=none"))
        # Empty pipe segments are skipped.
        self.assertIn("margin:-8px", rule("-m=8px||"))


class ImportantAndContentTests(unittest.TestCase):
    def test_important_component(self):
        out = rule("table=slate-6!")
        self.assertIn("!important", out)
        self.assertIn("border-collapse:collapse !important", out)

    def test_important_border_gradient(self):
        out = rule("border-gradient=3px|linear|teal-4|teal-12!")
        self.assertIn("!important", out)
        self.assertIn("@supports", out)

    def test_before_component_injects_content(self):
        out = rule("before:table=slate-6")
        self.assertIn('content:"";', out)
        self.assertIn("::before", out)

    def test_before_border_gradient_injects_content(self):
        out = rule("before:border-gradient=3px|linear|teal-4|teal-12")
        self.assertIn('content:"";', out)


class EscapeTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(css_escape(""), "")

    def test_null_and_control(self):
        self.assertIn("\ufffd", css_escape("\x00"))
        self.assertIn("\\1 ", css_escape("\x01"))

    def test_single_dash(self):
        self.assertEqual(css_escape("-"), "\\-")

    def test_leading_digit_and_specials(self):
        self.assertTrue(css_escape("1x").startswith("\\31 "))
        self.assertIn("\\:", css_escape("a:b"))
        self.assertIn("é", css_escape("é"))


class BodyDispatchTests(unittest.TestCase):
    def test_unknown_utility(self):
        self.assertEqual(rule("unknown=1"), "")

    def test_shadow_and_multi(self):
        self.assertIn("box-shadow:", rule("shadow=red-5"))
        self.assertIn("margin-left:8px", rule("mx=8px"))
        self.assertIn("margin-right:8px", rule("mx=8px"))

    def test_less_common_bodies(self):
        self.assertIn("flex-flow:row-wrap", rule("flex-flow=row-wrap"))
        self.assertIn("text-shadow:", rule("text-shadow=red-5"))
        self.assertIn("vertical-align:middle", rule("text-valign=middle"))
        self.assertIn("text-decoration-line:underline", rule("text-decoration=underline"))
        self.assertIn("text-decoration-line:underline", rule("text-underline=solid"))
        self.assertIn("::placeholder", rule("placeholder=blue-5"))
        self.assertIn("box-shadow:0 0 0 2px", rule("ring=blue-5"))

    def test_invalid_gradient(self):
        self.assertEqual(rule("bg-gradient=linear"), "")


class MultiValueTests(unittest.TestCase):
    def test_multi_box_shadow(self):
        out = rule("shadow=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff")
        self.assertIn(
            "box-shadow:7px 7px 14px 0 #c6cbd0, -7px -7px 14px 0 #ffffff",
            out,
        )

    def test_multi_text_shadow(self):
        out = rule("text-shadow=1px|1px|2px|0|red-5;2px|2px|3px|0|blue-5")
        self.assertIn("text-shadow:", out)
        self.assertIn(",", out.split("text-shadow:", 1)[1])

    def test_multi_shadow_with_palette(self):
        out = rule("shadow=2px|2px|4px|0|slate-20;-2px|-2px|4px|0|slate-1")
        self.assertIn("box-shadow:", out)
        self.assertIn("2px 2px 4px 0", out)
        self.assertIn("-2px -2px 4px 0", out)

    def test_multi_bg_gradient_layers(self):
        out = rule("bg-gradient=linear|red-5|blue-5;radial|teal-4|teal-12")
        self.assertIn("--qd-gradient:linear-gradient(", out)
        self.assertIn("radial-gradient(", out)
        # Two gradient layers -> border + image + 2 gradient clips.
        self.assertIn(
            "background-clip:border-area, border-box, border-box, border-box",
            out,
        )

    def test_multi_font_family(self):
        self.assertIn("font-family:Arial, serif", rule("text-font=Arial;serif"))

    def test_multi_bg_image(self):
        out = rule("bg-img=/a.png;/b.png")
        self.assertIn("--qd-image:url(/a.png), url(/b.png)", out)
        self.assertIn(
            "background-clip:border-area, border-box, border-box, border-box",
            out,
        )

    def test_single_shadow_still_works(self):
        self.assertIn("box-shadow:0 4px 8px", rule("shadow=red-5"))
        self.assertIn("box-shadow:none", rule("shadow=none"))


class BuildRuleGuardTests(unittest.TestCase):
    def test_missing_equals(self):
        self.assertEqual(rule("noclass"), "")

    def test_empty_utility_or_value(self):
        self.assertEqual(rule("=1"), "")
        self.assertEqual(rule("bg="), "")

    def test_non_negatable_utility(self):
        self.assertEqual(rule("-bg=red-5"), "")

    def test_ltr_and_unknown_variant(self):
        self.assertIn(":dir(ltr)", rule("ltr:text-align=left"))
        self.assertEqual(rule("nope:bg=red-5"), "")


class RegistryHelpersTests(unittest.TestCase):
    def test_utility_kind(self):
        self.assertIsNone(utility_kind("noclass"))
        self.assertEqual(utility_kind("bg=red-5"), "color")
        self.assertEqual(utility_kind("bg!=red-5"), "color")
        self.assertEqual(utility_kind("-m=8px"), "size")

    def test_is_base_component(self):
        self.assertFalse(is_base_component("noclass"))
        self.assertTrue(is_base_component("table=slate-6"))
        self.assertTrue(is_base_component("btn=blue-8"))
        self.assertTrue(is_base_component("input-text=blue-8"))
        self.assertFalse(is_base_component("bg=red-5"))

    def test_generate_css_dedupes_and_skips(self):
        rules = generate_css(["bg=red-5", "bg=red-5", "unknown=1"])
        self.assertEqual(len(rules), 1)
        self.assertIn("background-color:", rules[0])


if __name__ == "__main__":
    unittest.main()
