import unittest

from mcp_web_analyst import extract_main_text, extract_paragraphs

ARTICLE_PAGE = """
<html><head><title>Deep Sea Mining</title></head><body>
<nav class="top-nav"><a href="/">Home</a> <a href="/news">News</a></nav>
<div class="cookie-banner"><p>We use cookies to improve your experience on this site.</p></div>
<main><article>
<h1>Deep Sea Mining Faces New Scrutiny</h1>
<p>Regulators gathered in Kingston this week to debate whether mining
the ocean floor for cobalt and nickel can proceed without destroying
fragile ecosystems that scientists have only begun to map.</p>
<p>Industry groups argue that the minerals are essential for batteries,
while marine biologists warn that sediment plumes could smother
species found nowhere else on Earth.</p>
<h2>What happens next</h2>
<p>A decision is expected before the end of the year, and both sides
say the outcome will shape ocean policy for a generation.</p>
</article></main>
<aside class="related-stories"><p>Related: Ten gadgets you must see this week!</p></aside>
<footer><p>Copyright 2026 Example News. All rights reserved.</p></footer>
<script>var tracker = 1;</script>
</body></html>
"""

DIV_PAGE = """
<html><body>
<div class="header"><p>Example Site Header Navigation Menu Links</p></div>
<div class="content">
<p>Photosynthesis is the process by which green plants convert sunlight,
water, and carbon dioxide into oxygen and glucose, storing energy in
chemical bonds that sustain nearly all life on Earth.</p>
<p>The light-dependent reactions take place in the thylakoid membranes of
chloroplasts, where pigments such as chlorophyll absorb photons and
drive the production of ATP and NADPH.</p>
</div>
<div class="footer"><p>Footer text that should never appear in the output.</p></div>
</body></html>
"""


class TestMainTextExtraction(unittest.TestCase):
    def test_article_body_extracted(self):
        text = extract_main_text(ARTICLE_PAGE)
        self.assertIn("Regulators gathered in Kingston", text)
        self.assertIn("marine biologists warn", text)
        self.assertIn("Deep Sea Mining Faces New Scrutiny", text)

    def test_boilerplate_removed(self):
        text = extract_main_text(ARTICLE_PAGE)
        self.assertNotIn("We use cookies", text)
        self.assertNotIn("Related:", text)
        self.assertNotIn("Copyright 2026", text)
        self.assertNotIn("tracker", text)

    def test_div_heuristic(self):
        text = extract_main_text(DIV_PAGE)
        self.assertIn("Photosynthesis is the process", text)
        self.assertIn("thylakoid membranes", text)
        self.assertNotIn("Footer text", text)
        self.assertNotIn("Header Navigation", text)

    def test_paragraphs_split(self):
        paragraphs = extract_paragraphs(ARTICLE_PAGE)
        self.assertGreaterEqual(len(paragraphs), 3)
        self.assertTrue(all(p.strip() for p in paragraphs))

    def test_empty_input(self):
        self.assertEqual(extract_main_text(""), "")
        self.assertEqual(extract_main_text("<html><body></body></html>"), "")

    def test_link_list_page_not_mistaken_for_prose(self):
        html = (
            "<html><body><div class='content'>"
            "<p><a href='/a'>First link with quite a lot of anchor text here</a></p>"
            "<p><a href='/b'>Second link also carrying plenty of anchor text</a></p>"
            "<p>This paragraph is genuine prose with enough length to count "
            "as real content for the reader of the page.</p>"
            "</div></body></html>"
        )
        text = extract_main_text(html)
        self.assertIn("genuine prose", text)


if __name__ == "__main__":
    unittest.main()
