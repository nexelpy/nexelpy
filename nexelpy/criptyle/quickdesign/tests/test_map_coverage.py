"""Branch coverage for the body builders in ``map.py``.

These tests call the builders directly (including private helpers) so the
edge branches that ``build_rule`` filters out (empty values, invalid tokens)
are exercised too.
"""

import unittest

try:
    from quickdesign import map as m
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign import map as m


class ShadowTests(unittest.TestCase):
    def test_length_px(self):
        self.assertEqual(m._length_px("4"), "4px")
        self.assertEqual(m._length_px("0"), "0")
        self.assertEqual(m._length_px("4px"), "4px")

    def test_shadow_value_forms(self):
        self.assertEqual(m._shadow_value("none"), "none")
        self.assertIn("0 8px 8px", m._shadow_value("8px"))
        self.assertEqual(m._shadow_value("foo-bar"), "foo bar")

    def test_shadow_empty_layers(self):
        self.assertIsNone(m._shadow_body(";", "box-shadow"))
        self.assertIsNone(m._shadow_body("|", "box-shadow"))

    def test_shadow_compact_color_only(self):
        # A lone color still yields a (colored) shadow value.
        self.assertIsInstance(m._shadow_compact_value("red-5|"), str)
        self.assertIsNone(m._shadow_compact_value("|"))

    def test_shadow_bare_numbers_get_px(self):
        self.assertIn("2px 4px", m.shadow_body("0|2|4|0|red-5"))

    def test_text_shadow(self):
        self.assertIn("text-shadow:", m.text_shadow_body("red-5"))


class BorderTests(unittest.TestCase):
    def test_y_prefix(self):
        self.assertEqual(
            m._border_prefixes("border-y"), ("border-top", "border-bottom")
        )

    def test_style_only(self):
        self.assertEqual(m.border_body("solid", "border"), "border-style:solid;")

    def test_outline_offset(self):
        out = m.border_body("1px|dotted|red-5|2px", "outline")
        self.assertIn("outline-offset:2px", out)
        self.assertIn("outline-style:dotted", out)


class FlexTests(unittest.TestCase):
    def test_flow_empty(self):
        self.assertIsNone(m.flex_flow_body(""))

    def test_flow_with_wrap(self):
        self.assertEqual(m.flex_flow_body("row|wrap"), "flex-flow:row wrap;")
        self.assertEqual(m.flex_flow_body("col"), "flex-flow:column;")

    def test_short_pipe_and_raw(self):
        self.assertEqual(m.flex_short_body("1|1|auto"), "flex:1 1 auto;")
        self.assertEqual(m.flex_short_body("auto"), "flex:auto;")


class TypographyTests(unittest.TestCase):
    def test_align_variants(self):
        self.assertEqual(m.text_align_body("top"), "vertical-align:top;")
        self.assertEqual(m.text_align_body("justify"), "text-align:justify;")
        out = m.text_align_body("start-center")
        self.assertIn("text-align:start", out)
        self.assertIn("vertical-align:middle", out)
        self.assertIsNone(m.text_align_body("bad-bad"))

    def test_decoration_all_parts(self):
        self.assertIsNone(m.text_decoration_body(""))
        out = m.text_decoration_body("underline|dashed|red-5|2px")
        for piece in (
            "text-decoration-line:underline",
            "text-decoration-style:dashed",
            "text-decoration-color:",
            "text-decoration-thickness:2px",
        ):
            self.assertIn(piece, out)

    def test_underline_parts(self):
        self.assertIsNone(m.text_underline_body(""))
        out = m.text_underline_body("under|red-5|2px")
        self.assertIn("text-underline-position:under", out)
        self.assertIn("text-decoration-color:", out)
        self.assertIn("text-underline-offset:2px", out)

    def test_text_short(self):
        self.assertIsNone(m.text_short_body(""))
        out = m.text_short_body("1rem|Arial")
        self.assertIn("font-size:1rem", out)
        self.assertIn("font-family:Arial", out)
        out = m.text_short_body("bold|italic|red-5|1.5")
        for piece in ("font-weight:bold", "font-style:italic", "color:", "line-height:1.5"):
            self.assertIn(piece, out)

    def test_columns(self):
        self.assertEqual(m.columns_body("2|16px"), "columns:2 16px;")

    def test_placeholder(self):
        body = m.placeholder_body("red-5|14px")
        decl = body[1][0][1]
        self.assertIn("color:", decl)
        self.assertIn("font-size:14px", decl)
        self.assertIn("color:foo", m.placeholder_body("foo")[1][0][1])


class GradientTests(unittest.TestCase):
    def test_empty_and_unknown(self):
        self.assertIsNone(m.gradient_value(""))
        self.assertIsNone(m.gradient_value("foo|red-5|blue-5"))

    def test_stop_with_position(self):
        out = m.gradient_value("linear|0%:red-5|100%:blue-5")
        self.assertIn("linear-gradient(", out)
        self.assertIn("0%", out)

    def test_stop_invalid(self):
        self.assertIsNone(m.gradient_value("linear|:red-5|blue-5"))
        self.assertIsNone(m.gradient_value("linear|red-5"))

    def test_gradient_list_empty(self):
        self.assertIsNone(m.gradient_list_value(""))

    def test_text_gradient_invalid(self):
        self.assertIsNone(m.text_gradient_body("foo"))

    def test_border_gradient_invalid(self):
        self.assertIsNone(m.border_gradient_body(""))
        self.assertIsNone(m.border_gradient_body("2px|foo"))


class TransformTests(unittest.TestCase):
    def test_angle(self):
        self.assertEqual(m._angle("45"), "45deg")
        self.assertEqual(m._angle("45deg"), "45deg")

    def test_rotate_forms(self):
        self.assertEqual(m.rotate_body("x|45"), "rotate:1 0 0 45deg;")
        self.assertEqual(m.rotate_body("1|0|0|45"), "rotate:1 0 0 45deg;")
        self.assertIsNone(m.rotate_body("1|2|3"))

    def test_skew_empty(self):
        self.assertIsNone(m.skew_body(""))


class ListTests(unittest.TestCase):
    def test_list_empty(self):
        self.assertIsNone(m.list_body(""))

    def test_list_all_parts(self):
        out = m.list_body("disc|inside|url(a.png)")
        self.assertIn("list-style-type:disc", out)
        self.assertIn("list-style-position:inside", out)
        self.assertIn("list-style-image:url(a.png)", out)


class FilterTests(unittest.TestCase):
    def test_split_negative(self):
        self.assertEqual(m._split_filter_args("--2px"), ["-2px"])

    def test_hue_rotate_errors(self):
        self.assertIsNone(m._filter_part("hue-rotate-1-2"))
        self.assertIsNone(m._filter_part("hue-rotate-abc"))

    def test_alias_and_unknown(self):
        self.assertEqual(m._filter_part("blur"), "blur(1)")
        self.assertIsNone(m._filter_part("foo"))

    def test_filter_body_edges(self):
        self.assertEqual(m._filter_body("none", "filter"), "filter:none;")
        self.assertIsNone(m._filter_body("", "filter"))
        self.assertIsNone(m._filter_body("foo", "filter"))


class ComponentHelperTests(unittest.TestCase):
    def test_palette_and_contrast(self):
        self.assertEqual(m._palette_step("red"), (None, None))
        self.assertEqual(m._contrast_text("#123456"), "#fff")
        base, hover, active = m._color_steps("#123456")
        self.assertIn("color-mix", hover)
        self.assertIn("color-mix", active)

    def test_container_full(self):
        out = m.container_body("100%")
        self.assertIn("width:100%", out)
        self.assertNotIn("max-width", out)

    def test_inset_axis_empty(self):
        self.assertIsNone(m.inset_axis_body("x", ""))

    def test_isolate(self):
        self.assertEqual(m.isolate_body("false"), "isolation:auto;")
        self.assertEqual(m.isolate_body("weird"), "isolation:weird;")

    def test_object(self):
        self.assertEqual(m._object_parts("cover|center"), ["cover", "center"])
        self.assertEqual(
            m._object_parts("cover-center-30%"), ["cover", "center", "30%"]
        )
        self.assertEqual(m._object_parts("foo-bar"), ["foo", "bar"])
        self.assertIsNone(m.object_body(""))
        self.assertIn("object-position:center", m.object_body("cover-center"))

    def test_clip(self):
        self.assertEqual(m._clip_tokens(""), (None, []))
        self.assertEqual(m._clip_tokens("foo"), (None, []))
        self.assertIsNone(m.clip_body("foo"))
        even = m.clip_body("polygon-0-0|100%-0|100%-100%")
        self.assertIn("polygon(", even)
        self.assertIn(",", even)
        odd = m.clip_body("polygon-0-0|a")
        self.assertIn("polygon(0 0 a)", odd)
        self.assertIn("circle(50%)", m.clip_body("circle-50%"))
        self.assertIn("inset(0 round 12px)", m.clip_body("inset-0|round|12px"))
        self.assertIn("inset(10px)", m.clip_body("inset-10px"))
        self.assertIn("clip-path:path(", m.clip_body("path-M0-0"))

    def test_ring_width(self):
        self.assertIn("0 0 0 2px", m.ring_body("2px|red-5"))

    def test_table_and_reader_edges(self):
        self.assertIsNone(m.table_strip_body(""))
        self.assertIsNone(m.table_size_body("bad"))
        self.assertIsNone(m.reader_body("bad"))


if __name__ == "__main__":
    unittest.main()
