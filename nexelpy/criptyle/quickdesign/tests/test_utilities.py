"""Coverage for utility groups that the core converter tests do not touch.

These tests assert the generated declaration for one representative value per
utility family, so a regression in the registry or a value builder is caught.
"""

import unittest

try:
    from quickdesign.converter import build_rule
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign.converter import build_rule


def rule(token):
    return build_rule(token) or ""


class ContainerAndSpacingTests(unittest.TestCase):
    def test_container(self):
        out = rule("container=lg")
        self.assertIn("max-width:1024px", out)
        self.assertIn("margin-left:auto", out)

    def test_container_scale_matches_breakpoints(self):
        for token, width in (
            ("sm", "640px"),
            ("md", "768px"),
            ("lg", "1024px"),
            ("ws", "1280px"),
            ("ul", "1536px"),
            ("uw", "1920px"),
        ):
            self.assertIn(f"max-width:{width}", rule(f"container={token}"))

    def test_divide_and_space_between_children(self):
        self.assertIn("> * + *", rule("divide=slate-6"))
        self.assertIn("border-left:1px solid", rule("divide-x=1px"))
        self.assertIn("border-top:1px solid", rule("divide-y=1px"))
        self.assertIn("margin-left:8px", rule("space-x=8px"))
        self.assertIn("margin-top:8px", rule("space-y=8px"))

    def test_border_spacing(self):
        self.assertIn("border-spacing:2px 4px", rule("border-spacing=2px|4px"))


class ListTests(unittest.TestCase):
    def test_list_utilities(self):
        self.assertIn("list-style-type:disc", rule("list=disc"))
        self.assertIn("list-style-image:url(/a.png)", rule("list-img=url(/a.png)"))
        self.assertIn("list-style-type:square", rule("list-type=square"))
        self.assertIn("list-style-position:inside", rule("list-position=inside"))


class BackgroundImageTests(unittest.TestCase):
    def test_image_and_longhands(self):
        self.assertIn("--qd-image:url(/a.png)", rule("bg-img=/a.png"))
        self.assertIn("background-size:cover", rule("bg-img-size=cover"))
        self.assertIn("background-position:center", rule("bg-img-pos=center"))
        self.assertIn("background-repeat:no-repeat", rule("bg-img-repeat=no-repeat"))
        self.assertIn("background-attachment:fixed", rule("bg-img-attach=fixed"))
        self.assertIn("background-clip:text", rule("bg-img-clip=text"))
        self.assertIn("background-origin:content-box", rule("bg-origin=content-box"))


class TransformTests(unittest.TestCase):
    def test_transforms(self):
        self.assertIn("rotate:45deg", rule("rotate=45deg"))
        self.assertIn("rotate:1 0 0 10deg", rule("rotate-x=10deg"))
        self.assertIn("rotate:0 1 0 10deg", rule("rotate-y=10deg"))
        self.assertIn("rotate:0 0 1 10deg", rule("rotate-z=10deg"))
        self.assertIn("scale:1.2", rule("scale=1.2"))
        self.assertIn("translate:10px 20px", rule("translate=10px|20px"))
        self.assertIn("transform:skew(10deg)", rule("skew=10deg"))
        self.assertIn("transform-origin:center", rule("origin=center"))
        self.assertIn("perspective:800px", rule("perspective=800px"))


class LayoutTests(unittest.TestCase):
    def test_position_and_overflow(self):
        self.assertIn("position:absolute", rule("pos=absolute"))
        self.assertIn("z-index:10", rule("z=10"))
        self.assertIn("inset:0", rule("inset=0"))
        self.assertIn("left:1px", rule("inset-x=1px"))
        self.assertIn("right:1px", rule("inset-x=1px"))
        self.assertIn("top:2px", rule("inset-y=2px"))
        self.assertIn("overflow:hidden", rule("overflow=hidden"))
        self.assertIn("overflow-x:auto", rule("overflow-x=auto"))
        self.assertIn("visibility:hidden", rule("visible=hidden"))

    def test_box_and_object(self):
        self.assertIn("aspect-ratio:16/9", rule("aspect=16/9"))
        self.assertIn("float:left", rule("float=left"))
        self.assertIn("clear:both", rule("clear=both"))
        self.assertIn("mix-blend-mode:multiply", rule("blend=multiply"))
        self.assertIn("object-fit:cover", rule("object=cover"))
        self.assertIn("object-position:center", rule("object-pos=center"))
        self.assertIn("isolation:isolate", rule("isolate=isolate"))

    def test_clip(self):
        self.assertIn("clip-path:circle(50%)", rule("clip=circle-50%"))
        self.assertIn("clip-path:none", rule("clip=none"))


class TextExtraTests(unittest.TestCase):
    def test_truncate_clamp_selection_columns(self):
        self.assertIn("text-overflow:ellipsis", rule("t-truncate=1"))
        self.assertIn("-webkit-line-clamp:2", rule("t-clamp=2"))
        self.assertIn("::selection", rule("t-selection=blue-5"))
        self.assertIn("columns:2", rule("t-column=2"))
        self.assertIn("text-orientation:mixed", rule("t-orient=mixed"))
        self.assertIn("font-variant-numeric:tabular-nums", rule("t-numeric=tabular-nums"))
        self.assertIn("font-feature-settings:smcp", rule("t-feature=smcp"))


class FilterExtraTests(unittest.TestCase):
    def test_backdrop_and_chain(self):
        self.assertIn("backdrop-filter:blur(8px)", rule("backdrop-filter=blur-8px"))
        out = rule("filter=blur-4px|brightness-1.2")
        self.assertIn("filter:blur(4px) brightness(1.2)", out)


class ComponentTests(unittest.TestCase):
    def test_buttons(self):
        for token in ("btn=blue-8", "btn-glass=blue-8", "btn-neu=3"):
            out = rule(token)
            self.assertIn("display:inline-flex", out, token)

    def test_button_size_and_hover(self):
        out = rule("btn=blue-8")
        self.assertIn("font-size:1rem", out)
        self.assertIn("padding:0.45em 0.9em", out)
        self.assertNotIn("transform", out)
        self.assertIn("font-size:1.2rem", rule("btn-size=1.2rem"))
        self.assertIn("font-size:14px", rule("btn-size=14px"))

    def test_glass_button_levels(self):
        base = rule("btn-glass=blue-8")
        self.assertIn("background-color:transparent", base)
        self.assertNotIn("backdrop-filter", base)
        self.assertIn("border:1px solid rgb(", base)
        level = rule("btn-glass-5=blue-8")
        self.assertIn("backdrop-filter:blur(", level)
        self.assertIn("saturate(150%)", level)
        self.assertIn("background-color:rgba(", level)
        self.assertIn(":hover{background-color:rgba(", level)
        self.assertIn("color:rgb(", level.split(":hover", 1)[1])

    def test_neu_button_variants(self):
        raised = rule("btn-neu=3")
        self.assertIn("background-color:transparent", raised)
        self.assertIn("var(--qd-neu-shadow)", raised)
        self.assertIn("var(--qd-neu-highlight)", raised)
        self.assertIn("--qd-neu-d:3px", raised)
        self.assertIn(
            "box-shadow:var(--qd-neu-d) var(--qd-neu-d) "
            "calc(var(--qd-neu-d) * 2)",
            raised,
        )
        inset = rule("btn-neu-inset=3")
        self.assertIn("box-shadow:inset var(--qd-neu-d)", inset)
        self.assertIn("--qd-neu-d:1rem", rule("btn-neu=1rem"))
        self.assertEqual(rule("btn-neu-raised=3"), "")
        self.assertNotIn("transform", raised)

    def test_inputs(self):
        for token in (
            "input-text=blue-8",
            "input-area=blue-8",
            "input-select=blue-8",
            "input-file=blue-8",
            "input-color=blue-8",
        ):
            self.assertIn("box-sizing:border-box", rule(token), token)


class FlexExtraTests(unittest.TestCase):
    def test_flex_longhands(self):
        self.assertIn("flex-direction:row", rule("flex-dir=row"))
        self.assertIn("flex-wrap:wrap", rule("flex-wrap=wrap"))
        self.assertIn("flex:1", rule("flex-short=1"))
        self.assertIn("flex-grow:1", rule("flex-grow=1"))
        self.assertIn("flex-shrink:0", rule("flex-shrink=0"))
        self.assertIn("flex-basis:auto", rule("flex-basis=auto"))
        self.assertIn("order:2", rule("flex-order=2"))
        self.assertIn("align-self:center", rule("flex-self=center"))
        self.assertIn("align-content:space-between", rule("flex-content=between"))
        self.assertIn("justify-content:space-between", rule("flex-justify=between"))
        self.assertIn("align-items:center", rule("flex-items=center"))
        self.assertIn("gap:8px", rule("flex-gap=8px"))


class RadiusAndTablePropTests(unittest.TestCase):
    def test_corner_radii(self):
        self.assertIn("border-top-left-radius:4px", rule("br-tl=4px"))
        self.assertIn("border-top-right-radius:4px", rule("br-tr=4px"))
        self.assertIn("border-bottom-right-radius:4px", rule("br-br=4px"))
        self.assertIn("border-bottom-left-radius:4px", rule("br-bl=4px"))

    def test_table_properties(self):
        self.assertIn("table-layout:fixed", rule("table-layout=fixed"))
        self.assertIn("border-collapse:collapse", rule("border-collapse=collapse"))
        self.assertIn("caption-side:top", rule("caption-side=top"))
        self.assertIn("empty-cells:hide", rule("empty-cells=hide"))


if __name__ == "__main__":
    unittest.main()
