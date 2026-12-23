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
        self.assertIn("box-shadow:", rule("sh=red-5"))
        self.assertIn("margin-left:8px", rule("mx=8px"))
        self.assertIn("margin-right:8px", rule("mx=8px"))

    def test_less_common_bodies(self):
        self.assertIn("flex-flow:row-wrap", rule("flex-flow=row-wrap"))
        self.assertIn("text-shadow:", rule("t-shadow=red-5"))
        self.assertIn("vertical-align:middle", rule("t-valign=middle"))
        self.assertIn("text-decoration-line:underline", rule("t-decoration=underline"))
        self.assertIn("text-decoration-line:underline", rule("t-underline=solid"))
        self.assertIn("::placeholder", rule("placeholder=blue-5"))
        self.assertIn("box-shadow:0 0 0 2px", rule("ring=blue-5"))

    def test_invalid_gradient(self):
        self.assertEqual(rule("bg-gradient=linear"), "")
        self.assertEqual(rule("bg-gradient=linear-repeat|red-5|blue-5"), "")


class MultiValueTests(unittest.TestCase):
    def test_multi_box_shadow(self):
        out = rule("sh=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff")
        self.assertIn(
            "box-shadow:7px 7px 14px 0 #c6cbd0, -7px -7px 14px 0 #ffffff",
            out,
        )

    def test_multi_text_shadow(self):
        out = rule("t-shadow=1px|1px|2px|0|red-5;2px|2px|3px|0|blue-5")
        self.assertIn("text-shadow:", out)
        self.assertIn(",", out.split("text-shadow:", 1)[1])

    def test_multi_shadow_with_palette(self):
        out = rule("sh=2px|2px|4px|0|slate-20;-2px|-2px|4px|0|slate-1")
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
        self.assertIn("font-family:Arial, serif", rule("t-font=Arial;serif"))

    def test_font_family_underscore_space(self):
        self.assertIn(
            "font-family:DejaVu Sans, sans-serif",
            rule("t-font=DejaVu_Sans;sans-serif"),
        )

    def test_font_face_utility(self):
        out = rule("font-face=Vazirmatn|/static/fonts/Vazirmatn.woff2")
        self.assertIn("@font-face{", out)
        self.assertIn("font-family:Vazirmatn", out)
        self.assertIn('src:url("/static/fonts/Vazirmatn.woff2")', out)
        self.assertIn("font-display:swap", out)

    def test_font_face_optional_weight_and_style(self):
        out = rule("font-face=My_Font|/f.woff2|700|italic")
        self.assertIn("font-family:My Font", out)
        self.assertIn("font-weight:700", out)
        self.assertIn("font-style:italic", out)

    def test_neu_container(self):
        out = rule("neu=3")
        self.assertIn("--qd-neu-d:3px", out)
        self.assertIn("box-shadow:var(--qd-neu-d)", out)
        self.assertIn("background-color:transparent", out)
        self.assertIn("border-radius:1rem", out)

    def test_neu_container_inset(self):
        out = rule("neu-inset=2")
        self.assertIn("box-shadow:inset var(--qd-neu-d)", out)

    def test_glass_container(self):
        out = rule("glass=5")
        self.assertIn("backdrop-filter:blur(1.75px)", out)
        self.assertIn("background-color:color-mix", out)
        self.assertIn("border-radius:1rem", out)

    def test_mask_utility(self):
        out = rule("mask=/static/icon/home.svg")
        self.assertIn('mask-image:url("/static/icon/home.svg")', out)
        self.assertIn("-webkit-mask-image:url", out)
        self.assertIn("mask-size:contain", out)

    def test_svg_url_utility(self):
        out = rule("svg-url=/static/icon/home.svg")
        self.assertIn("background-color:currentColor", out)
        self.assertIn("display:inline-block", out)
        self.assertIn('mask-image:url("/static/icon/home.svg")', out)
        self.assertIn("width:1em", out)

    def test_svg_color_utility(self):
        out = rule("svg-color=/static/icon/home.svg")
        self.assertIn("background-color:currentColor", out)
        self.assertIn("display:inline-block", out)
        self.assertIn('mask-image:url("/static/icon/home.svg")', out)
        self.assertIn("mask-size:contain", out)
        self.assertIn("mask-image:var(--svg-url)", rule("svg-color=*"))
        self.assertIn("mask-image:var(--icon)", rule("svg-color=var(--icon)"))

    def test_svg_size_and_dimensions(self):
        self.assertIn("width:30px;height:30px", rule("svg-size=30px&30px"))
        self.assertIn("width:30px;height:30px", rule("svg-size=30px|30px"))
        self.assertIn("width:1rem;height:1rem", rule("svg-size=1rem"))
        self.assertIn("width:24px", rule("svg-w=24px"))
        self.assertIn("height:24px", rule("svg-h=24px"))

    def test_svg_tint(self):
        self.assertIn("background-color", rule("svg-fill=blue-6"))
        self.assertIn("background-color", rule("svg-stroke=blue-6"))
        self.assertEqual(rule("svg-strok=blue-6"), "")

    def test_multi_bg_image(self):
        out = rule("bg-img=/a.png;/b.png")
        self.assertIn("--qd-image:url(/a.png), url(/b.png)", out)
        self.assertIn(
            "background-clip:border-area, border-box, border-box, border-box",
            out,
        )

    def test_single_shadow_still_works(self):
        self.assertIn("box-shadow:0 4px 8px", rule("sh=red-5"))
        self.assertIn("box-shadow:none", rule("sh=none"))


class BuildRuleGuardTests(unittest.TestCase):
    def test_missing_equals(self):
        self.assertEqual(rule("noclass"), "")

    def test_empty_utility_or_value(self):
        self.assertEqual(rule("=1"), "")
        self.assertEqual(rule("bg="), "")

    def test_non_negatable_utility(self):
        self.assertEqual(rule("-bg=red-5"), "")

    def test_ltr_and_unknown_variant(self):
        self.assertIn(":dir(ltr)", rule("ltr:t-align=left"))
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


class CircleAndPopupTests(unittest.TestCase):
    def test_circle_fixed_size(self):
        out = rule("circle=3rem")
        self.assertIn("width:3rem", out)
        self.assertIn("height:3rem", out)
        self.assertIn("aspect-ratio:1/1", out)
        self.assertIn("border-radius:50%", out)
        self.assertIn("display:inline-flex", out)
        self.assertIn("align-items:center", out)
        self.assertIn("justify-content:center", out)

    def test_circle_auto(self):
        out = rule("circle=auto")
        self.assertIn("aspect-ratio:1/1", out)
        self.assertNotIn("width:", out)

    def test_popup_edges(self):
        top = rule("popup=center-top")
        self.assertIn("::before", top)
        self.assertIn("background-color:inherit", top)
        self.assertIn("top:calc(", top)
        left = rule("popup=start-center")
        self.assertIn("left:calc(", left)
        bottom = rule("popup=end-bottom")
        self.assertIn("bottom:calc(", bottom)
        self.assertIn("right:var(--qd-popup-offset", bottom)

    def test_popup_size_and_offset(self):
        self.assertIn("--qd-popup-size:1rem", rule("popup-size=1rem"))
        self.assertIn("--qd-popup-offset:1.2rem", rule("popup-offset=1.2rem"))

    def test_pointer_events(self):
        self.assertIn("pointer-events:none", rule("pointer=none"))
        self.assertIn("pointer-events:auto", rule("pointer=auto"))

    def test_zoom(self):
        self.assertEqual(rule("zoom=1.1"), ".zoom\\=1\\.1{zoom:1.1;}")
        self.assertEqual(rule("zoom=90%"), ".zoom\\=90\\%{zoom:90%;}")
        self.assertEqual(
            rule("hover:zoom=1.05"),
            ".hover\\:zoom\\=1\\.05:hover{zoom:1.05;}",
        )

    def test_transition_presets(self):
        self.assertIn("transition:all 150ms ease", rule("transition=fast"))
        self.assertIn("transition:none", rule("transition=none"))
        colors = rule("transition=colors")
        self.assertIn("background-color 200ms ease", colors)
        self.assertIn("box-shadow 200ms ease", colors)

    def test_transition_custom(self):
        self.assertIn(
            "transition:background-color 0.2s ease-out",
            rule("transition=bg|0.2s|ease-out"),
        )
        multi = rule("transition=bg|0.2s|ease;transform|0.3s|ease-out")
        self.assertIn("background-color 0.2s ease", multi)
        self.assertIn("transform 0.3s ease-out", multi)
        self.assertIn(
            "transition:all 200ms ease",
            rule("transition=200ms"),
        )
        transform = rule("transition=transform|1s|ease-out")
        self.assertIn("transform 1s ease-out", transform)
        self.assertIn("scale 1s ease-out", transform)
        colors = rule("transition=colors|1s|ease")
        self.assertIn("color 1s ease", colors)
        self.assertIn("background-color 1s ease", colors)


if __name__ == "__main__":
    unittest.main()
