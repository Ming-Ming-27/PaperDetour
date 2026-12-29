import unittest
from paperdetour.reader import render


class ReaderTest(unittest.TestCase):
    def test_do_not_render_untrusted_markup_or_urls(self):
        for url in ["javascript:alert(1)", "https://localhost/", "https://evil.test@other.example/"]:
            html = render([dict(id='a">', lane="focus", title="<svg onload=run()>",
                                abstract="<script>run()</script>", url=url)])
            for dangerous in ("<svg onload", "<script>run()", 'href="' + url):
                self.assertNotIn(dangerous, html)
            self.assertIn("feedback.json", html)

    def test_incomplete_rows_and_invalid_lanes(self):
        self.assertIn("No papers to show", render([], "en"))
        with self.assertRaises(ValueError):
            render([dict(id="x", lane="unknown")])
        with self.assertRaises(ValueError):
            render([dict(id="x", lane="focus")] * 2)
