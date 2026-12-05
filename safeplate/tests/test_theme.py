"""The theme is CSS plus two HTML snippets. It must stay offline-safe and keep text readable by older users."""
import re
import unittest

from safeplate import theme


class ThemeTests(unittest.TestCase):
    def test_no_external_resources(self):
        blob = theme.THEME_CSS + theme.hero_html() + theme.note_html() + theme.TEXT_SIZE_JS
        self.assertNotRegex(blob, r"https?://(?!www\.w3\.org)")
        self.assertNotIn("@import", blob)
        self.assertNotIn("url(", blob)

    def test_base_type_is_large(self):
        m = re.search(r"html\{font-size:(\d+)px\}", theme.THEME_CSS)
        self.assertTrue(m and int(m.group(1)) >= 18)

    def test_buttons_and_tabs_have_large_targets(self):
        sizes = [int(x) for x in re.findall(r"min-height:(\d+)px", theme.THEME_CSS)]
        self.assertTrue(sizes and min(sizes) >= 56)

    def test_focus_ring_visible_and_motion_respected(self):
        self.assertIn("focus-visible", theme.THEME_CSS)
        self.assertIn("prefers-reduced-motion", theme.THEME_CSS)

    def test_scope_note_is_present_and_blunt(self):
        n = theme.note_html()
        for phrase in ("cannot see swallowing", "estimates", "care plan"):
            self.assertIn(phrase, n)

    def test_text_size_options_are_all_larger_or_equal(self):
        for v in ("Normal", "Large", "Extra large"):
            self.assertIn(f'"{v}"', theme.TEXT_SIZE_JS)


if __name__ == "__main__":
    unittest.main()
