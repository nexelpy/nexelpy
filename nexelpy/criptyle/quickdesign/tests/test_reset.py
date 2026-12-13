"""Coverage for ``inherit`` / ``no-inherit`` property mapping."""

import unittest

try:
    from quickdesign.maps.utilities import UTILITIES
    from quickdesign.reset import INHERITED_PROPERTIES, inherit_body, properties_for
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign.maps.utilities import UTILITIES
    from nexelpy.criptyle.quickdesign.reset import (
        INHERITED_PROPERTIES,
        inherit_body,
        properties_for,
    )


class ResetTests(unittest.TestCase):
    def test_all_inherited_properties(self):
        out = inherit_body("*", "inherit")
        for prop in INHERITED_PROPERTIES:
            self.assertIn(f"{prop}:inherit;", out)
        self.assertEqual(inherit_body("all", "initial"), inherit_body("*", "initial"))

    def test_every_registered_utility_maps_without_error(self):
        # Exercises every branch in ``properties_for``.
        for name in UTILITIES:
            properties_for(name)
            inherit_body(name, "inherit")

    def test_specific_utilities(self):
        self.assertEqual(properties_for("bg"), ["background-color"])
        self.assertEqual(properties_for("mx"), ["margin-left", "margin-right"])
        self.assertEqual(properties_for("border-x"), ["border-left", "border-right"])
        self.assertEqual(properties_for("shadow"), ["box-shadow"])
        self.assertEqual(properties_for("shadow-color"), ["box-shadow"])
        self.assertEqual(properties_for("text-shadow-blur"), ["text-shadow"])
        self.assertEqual(properties_for("text-align"), ["text-align", "vertical-align"])
        self.assertEqual(properties_for("rotate-x"), ["rotate"])
        self.assertEqual(properties_for("inset-x"), ["left", "right"])
        self.assertEqual(properties_for("inset-y"), ["top", "bottom"])
        self.assertEqual(
            properties_for("text-underline"),
            [
                "text-decoration-line",
                "text-underline-position",
                "text-decoration-color",
                "text-underline-offset",
            ],
        )
        self.assertEqual(
            properties_for("text"),
            [
                "font-size",
                "color",
                "font-weight",
                "font-style",
                "line-height",
                "font-family",
            ],
        )
        self.assertEqual(properties_for("container"), [
            "width", "max-width", "margin-left", "margin-right",
        ])

    def test_unknown_and_empty(self):
        self.assertEqual(properties_for("does-not-exist"), [])
        self.assertIsNone(inherit_body("does-not-exist", "inherit"))
        self.assertIsNone(inherit_body("", "inherit"))

    def test_pipe_separated_and_deduplicated(self):
        out = inherit_body("bg|bg|text-color", "initial")
        self.assertEqual(out, "background-color:initial;color:initial;")


if __name__ == "__main__":
    unittest.main()
