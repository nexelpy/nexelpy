"""The preflight reset should keep a readable type scale."""

import unittest

try:
    from quickdesign.preflight import preflight_rules
except ImportError:  # installed inside the nexelpy package
    from nexelpy.criptyle.quickdesign.preflight import preflight_rules


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.rules = preflight_rules()
        self.joined = "".join(self.rules)

    def test_returns_fresh_copy(self):
        self.assertIsNot(self.rules, preflight_rules())

    def test_headings_have_distinct_sizes(self):
        self.assertIn("h1{font-size:2rem;}", self.rules)
        self.assertIn("h6{font-size:0.875rem;}", self.rules)
        self.assertNotIn("font-size:inherit", self.joined)

    def test_box_model_and_media(self):
        self.assertIn("box-sizing:border-box", self.joined)
        self.assertIn("display:block", self.joined)

    def test_paragraph_line_height(self):
        self.assertIn("p{line-height:1.6;}", self.rules)


if __name__ == "__main__":
    unittest.main()
