"""Automated checks for QuickDesign's class -> CSS conversion.

Run with:  python3 -m unittest discover -s tests -v
"""

import unittest

try:
    from quickdesign.converter import build_rule, generate_css, split_classes
    from quickdesign.map import _with_alpha
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign.converter import (
        build_rule,
        generate_css,
        split_classes,
    )
    from nexelpy.criptyle.quickdesign.map import _with_alpha


def rule(token):
    return build_rule(token) or ""


class CoreSyntaxTests(unittest.TestCase):
    def test_color(self):
        self.assertIn("background-color:rgb(", rule("bg=red-5"))
        self.assertEqual(rule("bg=none"), ".bg\\=none{background-color:transparent;}")

    def test_compact_border_overrides_simple(self):
        rules = generate_css(split_classes("border=slate-20 border=1px|dotted|teal-6"))
        self.assertEqual(len(rules), 2)
        self.assertIn("border-width:1px", rules[1])
        self.assertIn("border-style:dotted", rules[1])

    def test_calc_underscores(self):
        self.assertIn("width:calc(100% - 2rem)", rule("w=calc(100%_-_2rem)"))


class ModifierTests(unittest.TestCase):
    def test_negative_prefix_and_value(self):
        self.assertIn("margin:-8px", rule("-m=8px"))
        self.assertIn("margin:-8px", rule("m=-8px"))

    def test_important_forms(self):
        self.assertIn("!important", rule("bg=!blue-1"))
        self.assertIn("!important", rule("bg!=blue-2"))
        self.assertIn("!important", rule("bg=blue-1!"))

    def test_space_between_children(self):
        self.assertIn("> * + *", rule("space-x=8px"))
        self.assertIn("margin-left:8px", rule("space-x=8px"))

    def test_reader(self):
        self.assertIn("clip:rect(0,0,0,0)", rule("reader=screen-only"))
        self.assertIn("position:static", rule("reader=visible"))


class VariantTests(unittest.TestCase):
    def test_breakpoints(self):
        self.assertIn("@media (min-width:640px)", rule("sm:bg=red-5"))
        self.assertIn("@media (max-width:768px)", rule("max-md:bg=red-5"))
        self.assertIn("@media (min-width:1920px)", rule("uw:bg=red-5"))
        self.assertEqual(rule("xl:bg=red-5"), "")
        self.assertEqual(rule("2k:bg=red-5"), "")
        self.assertEqual(rule("4k:bg=red-5"), "")

    def test_breakpoint_scale(self):
        for token, width in (
            ("sm", 640),
            ("md", 768),
            ("lg", 1024),
            ("ws", 1280),
            ("ul", 1536),
            ("uw", 1920),
        ):
            self.assertIn(
                f"@media (min-width:{width}px)", rule(f"{token}:bg=red-5")
            )
            self.assertIn(
                f"@media (max-width:{width}px)", rule(f"max-{token}:bg=red-5")
            )

    def test_media_states(self):
        self.assertIn(':root[data-theme="dark"]', rule("dark:bg=slate-18"))
        self.assertIn("@media print", rule("print:bg=red-5"))
        self.assertIn("prefers-reduced-motion", rule("motion-reduce:filter=blur-2px"))

    def test_dark_supports_manual_data_theme(self):
        out = rule("dark:bg=slate-18")
        self.assertIn(':root[data-theme="dark"]', out)
        self.assertNotIn("prefers-color-scheme", out)

    def test_dark_stacks_with_breakpoint(self):
        out = rule("dark:sm:bg=slate-18")
        self.assertIn("@media (min-width:640px)", out)
        self.assertIn(':root[data-theme="dark"]', out)

    def test_light_supports_manual_data_theme(self):
        out = rule("light:bg=white")
        self.assertIn(':root[data-theme="light"]', out)
        self.assertNotIn("prefers-color-scheme", out)

    def test_structural_variants(self):
        self.assertIn(".group:hover ", rule("group-hover:bg=red-5"))
        self.assertIn(".peer:checked ~ ", rule("peer-checked:bg=green-5"))
        self.assertIn('content:"";', rule("before:bg=red-5"))
        self.assertIn("::placeholder", rule("placeholder:t-color=slate-8"))
        self.assertIn(":dir(rtl)", rule("rtl:t-align=right"))
        self.assertIn('[aria-expanded="true"]', rule("aria-expanded:bg=red-5"))
        self.assertIn("[data-active]", rule("data-active:bg=red-5"))


class FilterTests(unittest.TestCase):
    def test_drop_shadow_with_rgba(self):
        out = rule("filter=drop-shadow-2px-2px-4px-rgba(0,0,0,0.3)")
        self.assertIn("drop-shadow(2px 2px 4px rgba(0,0,0,0.3))", out)

    def test_drop_shadow_with_hex(self):
        out = rule("filter=drop-shadow-2px-2px-4px-#00000066")
        self.assertIn("drop-shadow(2px 2px 4px #00000066)", out)

    def test_hue_rotate(self):
        self.assertIn("hue-rotate(90deg)", rule("filter=hue-rotate-90deg"))
        self.assertIn("hue-rotate(-90deg)", rule("filter=hue-rotate--90"))

    def test_raw_filter_kept(self):
        self.assertIn("filter:blur(4px)", rule("filter=blur(4px)"))


class BackgroundCompositionTests(unittest.TestCase):
    def test_gradient_and_image_share_vars(self):
        grad = rule("bg-gradient=linear|teal-4|teal-12")
        image = rule("bg-img=/static/bg.png")
        self.assertIn("--qd-gradient:", grad)
        self.assertIn("--qd-image:", image)
        self.assertIn("var(--qd-image, none), var(--qd-gradient, none)", grad)
        self.assertIn("var(--qd-image, none), var(--qd-gradient, none)", image)

    def test_text_gradient_no_fill_lock(self):
        out = rule("t-gradient=linear|teal-4|teal-12")
        self.assertIn("color:transparent", out)
        self.assertNotIn("-webkit-text-fill-color", out)

    def test_border_gradient_uses_border_area_with_fallback(self):
        out = rule("border-gradient=3px|linear|to-right|teal-4|teal-12")
        self.assertIn("border:3px solid transparent", out)
        self.assertIn("@supports (background-clip: border-area)", out)
        self.assertIn("background-clip:border-area", out)
        self.assertIn("@supports not (background-clip: border-area)", out)
        self.assertIn("::before", out)
        # The pseudo-element must only exist inside the fallback block.
        self.assertLess(
            out.index("@supports not (background-clip: border-area)"),
            out.index("::before"),
        )

    def test_border_gradient_composes_with_bg(self):
        stack = (
            "background-image:var(--qd-border, none), "
            "var(--qd-image, none), var(--qd-gradient, none)"
        )
        clip = "background-clip:border-area, border-box, border-box"
        grad = rule("bg-gradient=linear|teal-4|teal-12")
        image = rule("bg-img=/static/bg.png")
        border = rule("border-gradient=3px|linear|teal-4|teal-12")
        for out in (grad, image, border):
            self.assertIn(stack, out)
            self.assertIn(clip, out)
        self.assertIn("--qd-gradient:", grad)
        self.assertIn("--qd-image:", image)
        self.assertIn("--qd-border:", border)


class TypographyTests(unittest.TestCase):
    def test_text_shorthand_classification(self):
        self.assertIn("line-height:1.5", rule("t=1.5"))
        self.assertIn("font-weight:700", rule("t=700"))
        self.assertIn("font-weight:bold", rule("t=bold"))
        self.assertIn("font-style:italic", rule("t=italic"))
        self.assertIn("font-size:1.2rem", rule("t=1.2rem|teal-6"))

    def test_text_align_x_first_only(self):
        self.assertIn("text-align:end", rule("t-align=end-top"))
        self.assertIn("vertical-align:top", rule("t-align=end-top"))
        self.assertEqual(rule("t-align=top-end"), "")


class BoxTests(unittest.TestCase):
    def test_radius_compact(self):
        self.assertIn("border-radius:1px 2px 3px 4px", rule("br=1px|2px|3px|4px"))

    def test_radius_pair_shorthands(self):
        self.assertIn("border-bottom-left-radius:6px", rule("br-b=6px"))
        self.assertIn("border-bottom-right-radius:6px", rule("br-b=6px"))
        self.assertIn("border-top-left-radius:6px", rule("br-t=6px"))
        self.assertIn("border-top-right-radius:6px", rule("br-t=6px"))
        self.assertIn("border-top-right-radius:6px", rule("br-r=6px"))
        self.assertIn("border-bottom-right-radius:6px", rule("br-r=6px"))
        self.assertIn("border-top-left-radius:6px", rule("br-l=6px"))
        self.assertIn("border-bottom-left-radius:6px", rule("br-l=6px"))

    def test_pipe_values_become_spaces_for_size_utilities(self):
        self.assertIn("padding:12px 24px", rule("p=12px|24px"))
        self.assertIn("margin:1px 2px 3px 4px", rule("m=1px|2px|3px|4px"))
        self.assertIn("gap:12px 24px", rule("gap=12px|24px"))
        self.assertIn("font-family:Arial sans-serif", rule("t-font=Arial|sans-serif"))
        self.assertIn("grid-auto-columns:100px 1fr", rule("grid-auto-cols=100px|1fr"))

    def test_outline_offset(self):
        self.assertIn("outline-offset:4px", rule("outline=2px|solid|teal-6|4px"))
        self.assertIn("outline-offset:4px", rule("outline-offset=4px"))

    def test_border_sides(self):
        out = rule("border-b=2px|solid|red-8")
        self.assertIn("border-bottom-width:2px", out)
        self.assertIn("border-bottom-style:solid", out)
        self.assertIn("border-bottom-color:rgb(", out)
        self.assertNotIn("border-top", out)

    def test_border_axis(self):
        out = rule("border-x=1px")
        self.assertIn("border-left-width:1px", out)
        self.assertIn("border-right-width:1px", out)
        self.assertNotIn("border-top", out)

    def test_border_single_properties(self):
        self.assertEqual(rule("border-width=1px"), ".border-width\\=1px{border-width:1px;}")
        self.assertIn("border-style:dashed", rule("border-style=dashed"))
        self.assertIn("border-color:var(--qd-line)", rule("border-color=line"))
        self.assertIn("outline-color:rgb(", rule("outline-color=red-8"))

    def test_border_side_longhands(self):
        self.assertIn("border-top-width:1px", rule("border-width-t=1px"))
        self.assertIn("border-left-color:var(--qd-line)", rule("border-color-x=line"))
        self.assertIn("border-bottom-style:dashed", rule("border-style-y=dashed"))
        self.assertEqual(rule("border-t-width=1px"), "")
        self.assertEqual(rule("border-x-color=line"), "")
        self.assertEqual(rule("border-y-style=dashed"), "")


class ThemeTests(unittest.TestCase):
    def test_theme_token_resolves_to_custom_property(self):
        self.assertIn("background-color:var(--qd-surface)", rule("bg=surface"))
        self.assertIn("color:var(--qd-fg)", rule("t-color=fg"))
        self.assertIn("border-color:var(--qd-line)", rule("border=line"))

    def test_theme_token_rejects_at_prefix(self):
        self.assertEqual(rule("bg=@surface"), "")
        self.assertEqual(rule("t-color=@fg"), "")
        self.assertEqual(rule("border=1px|solid|@line"), "")

    def test_unknown_variable_is_skipped(self):
        self.assertEqual(rule("bg=@unknown"), "")
        self.assertEqual(rule("border=1px|solid|@unknown"), "")


class LonghandTests(unittest.TestCase):
    def test_shadow_components_compose(self):
        for token in ("sh-x=2px", "sh-y=6px", "sh-blur=12px",
                      "sh-spread=1px", "sh-color=line"):
            out = rule(token)
            self.assertIn("box-shadow:var(--qd-sh-x,0)", out)
        self.assertIn("--qd-sh-color:var(--qd-line)", rule("sh-color=line"))

    def test_text_shadow_components_compose(self):
        out = rule("t-shadow-blur=4px")
        self.assertIn("--qd-t-shadow-blur:4px", out)
        self.assertIn("text-shadow:var(--qd-t-shadow-x,0)", out)

    def test_ring_components(self):
        self.assertIn("--qd-ring-width:3px", rule("ring-width=3px"))
        self.assertIn("--qd-ring-color:rgb(", rule("ring-color=blue-5"))

    def test_columns_and_object_fit_longhands(self):
        self.assertIn("column-width:200px", rule("column-width=200px"))
        self.assertIn("column-count:3", rule("column-count=3"))
        self.assertIn("column-width:200px", rule("t-column-width=200px"))
        self.assertIn("column-count:3", rule("t-column-count=3"))
        self.assertIn("object-fit:cover", rule("object-fit=cover"))

    def test_gap_longhands(self):
        self.assertIn("column-gap:8px", rule("gap-x=8px"))
        self.assertIn("row-gap:12px", rule("gap-y=12px"))


class RuleTests(unittest.TestCase):
    def test_hr_full(self):
        out = rule("hr=2px|80%|blue-6|dashed")
        self.assertIn("width:80%", out)
        self.assertIn("border-width:0", out)
        self.assertIn("border-top:2px dashed rgb(", out)

    def test_vr_full(self):
        out = rule("vr=2px|60%|blue-6|dotted")
        self.assertIn("height:60%", out)
        self.assertIn("width:0", out)
        self.assertIn("border-left:2px dotted rgb(", out)

    def test_rule_defaults_and_any_order(self):
        out = rule("hr=blue-6")
        self.assertIn("width:100%", out)
        self.assertIn("background-color:rgb(", out)
        self.assertIn("border-top:2px dashed var(--qd-line)", rule("hr=dashed|2px|80%"))

    def test_rule_style_aliases(self):
        self.assertIn("border-top:1px dashed", rule("hr=dash"))
        self.assertIn("border-left:1px dotted", rule("vr=dot"))

    def test_rule_gradient_overrides_color(self):
        out = rule("hr-gradient=linear|to-right|blue-6|pink-6")
        self.assertIn("background-image:linear-gradient(", out)
        self.assertIn(
            "background-image:linear-gradient(to bottom",
            rule("vr-gradient=linear|to-bottom|blue-6|pink-6"),
        )
        self.assertEqual(rule("hr-gradient=linear"), "")

    def test_rule_shadow(self):
        self.assertIn(
            "box-shadow:0 2px 8px rgba(0,0,0,0.25)",
            rule("hr-shadow=0|2px|8px|rgba(0,0,0,0.25)"),
        )
        self.assertIn("box-shadow:", rule("vr-shadow=blue-6"))
        self.assertIn("box-shadow:none", rule("hr-shadow=none"))

    def test_rule_radius_composes(self):
        rules = generate_css(split_classes("hr=2px|80%|blue-6 br=999px"))
        joined = "\n".join(rules)
        self.assertIn("background-color:rgb(", joined)
        self.assertIn("border-radius:999px", joined)


class AlphaTests(unittest.TestCase):
    def test_hex_to_rgba(self):
        self.assertEqual(_with_alpha("#3366ff", 0.5), "rgba(51,102,255,0.5)")
        self.assertEqual(_with_alpha("#36f", 0.5), "rgba(51,102,255,0.5)")

    def test_rgb_to_rgba(self):
        self.assertEqual(_with_alpha("rgb(10,20,30)", 0.2), "rgba(10,20,30,0.2)")

    def test_current_color_uses_color_mix(self):
        self.assertIn("color-mix(", _with_alpha("currentColor", 0.2))


class SwitchTests(unittest.TestCase):
    def test_no_pseudo_element_knob(self):
        out = rule("input-switch=blue-8")
        self.assertNotIn("::after", out)
        self.assertIn("radial-gradient", out)

    def test_size_variants_scale_toggle_controls(self):
        for kind in ("input-check", "input-radio", "input-switch", "input-range"):
            medium = rule(f"{kind}=blue-8")
            self.assertIn("font-size:1rem", medium, kind)
            self.assertIn(
                "font-size:1.2rem",
                rule(f"{kind}-size=1.2rem"),
                kind,
            )


class TableComponentTests(unittest.TestCase):
    def test_base_styles_descendants(self):
        out = rule("table=slate-6")
        self.assertIn("border-collapse:collapse", out)
        self.assertIn(" th{", out)
        self.assertIn(" td{", out)
        self.assertIn("background-color:rgb(", out)

    def test_strip_two_colors(self):
        out = rule("table-strip=blue-3|teal-3")
        self.assertIn("tbody tr:nth-child(odd)", out)
        self.assertIn("tbody tr:nth-child(even)", out)
        self.assertEqual(out.count("background-color:"), 2)

    def test_strip_single_color(self):
        out = rule("table-strip=slate-3")
        self.assertIn("tbody tr:nth-child(odd)", out)
        self.assertNotIn("nth-child(even)", out)

    def test_hover_and_border_and_size(self):
        self.assertIn("tbody tr:hover", rule("table-hover=blue-2"))
        border = rule("table-border=slate-5")
        self.assertIn(" th{", border)
        self.assertIn(" td{", border)
        self.assertIn("font-size:0.85rem", rule("table-size=sm"))

    def test_only_table_class_needed(self):
        rules = generate_css(
            split_classes("table=slate-6 table-strip=blue-3|teal-3 table-hover=blue-2")
        )
        joined = "".join(rules)
        self.assertIn(" tbody tr:nth-child(odd)", joined)
        self.assertIn(" tbody tr:hover", joined)

    def test_base_has_overflow_hidden_for_radius(self):
        self.assertIn("overflow:hidden", rule("table=slate-6"))

    def test_utility_overrides_component_defaults(self):
        # Even though w=50% may first appear earlier in the project, the table
        # base must be emitted before utilities so w=50% wins.
        rules = generate_css(
            split_classes("w=50% table=slate-6 br=1rem")
        )
        joined = "\n".join(rules)
        self.assertLess(joined.index("width:100%"), joined.index("width:50%"))
        self.assertLess(
            joined.index("overflow:hidden"), joined.index("border-radius:1rem")
        )


class InheritTests(unittest.TestCase):
    def test_inherit_all(self):
        out = rule("inherit=*")
        self.assertIn("font:inherit", out)
        self.assertIn("color:inherit", out)
        self.assertNotIn("all:inherit", out)
        self.assertNotIn("display:", out)

    def test_no_inherit_all(self):
        out = rule("no-inherit=*")
        self.assertIn("font:initial", out)
        self.assertIn("color:initial", out)
        self.assertNotIn("all:initial", out)
        self.assertNotIn("display:", out)

    def test_inherit_named_utilities(self):
        out = rule("inherit=t-color|bg|m|sh|border")
        for decl in (
            "color:inherit",
            "background-color:inherit",
            "margin:inherit",
            "box-shadow:inherit",
            "border:inherit",
        ):
            self.assertIn(decl, out)

    def test_no_inherit_named_utilities(self):
        out = rule("no-inherit=bg|m")
        self.assertIn("background-color:initial", out)
        self.assertIn("margin:initial", out)

    def test_inherit_unknown_is_none(self):
        self.assertEqual(rule("inherit=unknownthing"), "")
    def test_all_alias(self):
        self.assertIn("font:inherit", rule("inherit=all"))
        self.assertIn("font:initial", rule("no-inherit=all"))


class GridTests(unittest.TestCase):
    def test_col_primitive_is_width_only(self):
        out = rule("col=2")
        self.assertIn("flex:0 0 16.666667%", out)
        self.assertIn("width:16.666667%", out)
        self.assertIn("max-width:16.666667%", out)
        self.assertNotIn("display:flex", out)

    def test_col_auto_and_full(self):
        self.assertIn("flex:1 1 0%", rule("col=auto"))
        self.assertIn("width:100%", rule("col=full"))

    def test_col_composes_with_flex(self):
        rules = generate_css(split_classes("col=2 flex=col"))
        self.assertEqual(len(rules), 2)
        self.assertIn("display:flex", rules[0])
        self.assertIn("width:16.666667%", rules[1])

    def test_flex_defaults_align_start_start(self):
        for token in ("flex=row", "flex=col"):
            out = rule(token)
            self.assertIn("justify-content:flex-start", out)
            self.assertIn("align-items:flex-start", out)
            self.assertIn("align-content:flex-start", out)

    def test_flex_col_span_presets_removed(self):
        self.assertEqual(rule("flex=col-6"), "")
        self.assertEqual(rule("flex=col-6-start-start"), "")

    def test_preset_columns(self):
        self.assertIn("display:grid", rule("grid=3"))
        self.assertIn("repeat(3,minmax(0,1fr))", rule("grid=3"))

    def test_preset_columns_rows(self):
        out = rule("grid=2x3")
        self.assertIn("repeat(2,minmax(0,1fr))", out)
        self.assertIn("repeat(3,minmax(0,1fr))", out)

    def test_preset_auto_and_center(self):
        self.assertIn("auto-fit", rule("grid=auto-200px"))
        self.assertIn("place-items:center", rule("grid=center"))

    def test_template_utilities(self):
        self.assertIn("grid-template-columns:1fr 2fr 1fr", rule("grid-cols=1fr|2fr|1fr"))
        self.assertIn("grid-template-rows:repeat(2,1fr)", rule("grid-rows=repeat(2,1fr)"))

    def test_gap_and_alignment(self):
        self.assertIn("gap:16px", rule("grid-gap=16px"))
        self.assertIn("column-gap:8px", rule("grid-gap-x=8px"))
        self.assertIn("justify-content:space-between", rule("grid-justify=between"))
        self.assertIn("align-content:center", rule("grid-content=center"))
        self.assertIn("align-items:center", rule("grid-items=center"))
        self.assertIn("justify-items:start", rule("grid-justify-items=start"))

    def test_flow(self):
        self.assertIn("grid-auto-flow:column dense", rule("grid-flow=col-dense"))

    def test_placement(self):
        self.assertIn("grid-column:span 2 / span 2", rule("grid-col=2"))
        self.assertIn("grid-column:1/3", rule("grid-col=1/3"))
        self.assertIn("grid-row:span 2 / span 2", rule("grid-row=2"))
        self.assertIn("grid-area:header", rule("grid-area=header"))

    def test_utility_overrides_preset(self):
        rules = generate_css(split_classes("grid-cols=200px grid=3"))
        joined = "\n".join(rules)
        # grid preset is base layer, grid-cols utility wins
        self.assertLess(joined.index("repeat(3"), joined.index("200px"))


if __name__ == "__main__":
    unittest.main()
