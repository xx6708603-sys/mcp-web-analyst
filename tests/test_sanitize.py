import unittest

from mcp_web_analyst import sanitize_html, strip_dangerous


class TestSanitize(unittest.TestCase):
    def test_script_and_style_removed(self):
        html = "<p>hi</p><script>alert(1)</script><style>p{color:red}</style>"
        out = sanitize_html(html)
        self.assertNotIn("alert", out)
        self.assertNotIn("color:red", out)
        self.assertIn("<p>hi</p>", out)

    def test_event_handlers_stripped(self):
        out = sanitize_html('<p onclick="evil()" onmouseover="x()">text</p>')
        self.assertNotIn("onclick", out)
        self.assertNotIn("evil", out)
        self.assertIn("text", out)

    def test_javascript_href_dropped(self):
        out = sanitize_html('<a href="javascript:alert(1)">click</a>')
        self.assertNotIn("javascript:", out)
        self.assertIn("click", out)

    def test_obfuscated_javascript_href_dropped(self):
        out = sanitize_html('<a href="java\tscript:alert(1)">click</a>')
        self.assertNotIn("script:", out.replace("\t", ""))

    def test_safe_links_kept(self):
        out = sanitize_html('<a href="https://example.com/a?b=1&amp;c=2" title="t">ok</a>')
        self.assertIn('href="https://example.com/a?b=1&amp;c=2"', out)
        self.assertIn('title="t"', out)

    def test_iframe_and_form_removed(self):
        html = '<iframe src="https://evil.example"></iframe><form><input value="x"></form><p>keep</p>'
        out = sanitize_html(html)
        self.assertNotIn("iframe", out)
        self.assertNotIn("form", out)
        self.assertIn("keep", out)

    def test_text_is_escaped(self):
        out = sanitize_html("<p>1 < 2 & 3 > 2</p>")
        self.assertIn("1 &lt; 2 &amp; 3 &gt; 2", out)

    def test_img_onerror_stripped_src_kept(self):
        out = sanitize_html('<img src="cat.png" alt="cat" onerror="evil()">')
        self.assertIn('src="cat.png"', out)
        self.assertIn('alt="cat"', out)
        self.assertNotIn("onerror", out)

    def test_unknown_tag_unwrapped(self):
        out = sanitize_html("<marquee><b>bold</b></marquee>")
        self.assertNotIn("marquee", out)
        self.assertIn("<b>bold</b>", out)

    def test_strip_dangerous_report(self):
        result = strip_dangerous('<script>x</script><p onclick="y()">t</p><a href="javascript:z">l</a>')
        self.assertEqual(result["report"]["removed_elements"], 1)
        self.assertGreaterEqual(result["report"]["removed_attributes"], 1)
        self.assertEqual(result["report"]["removed_urls"], 1)
        self.assertNotIn("script", result["html"])


if __name__ == "__main__":
    unittest.main()
