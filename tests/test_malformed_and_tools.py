import unittest

from mcp_web_analyst import analyze_page, call_tool, list_tools, parse_html, sanitize_html


class TestMalformedHtml(unittest.TestCase):
    def test_unclosed_tags(self):
        html = "<div><p>First paragraph is long enough to be real prose content here<p>Second paragraph also carries enough prose to count as content"
        report = analyze_page(html)
        self.assertIn("First paragraph", report["main_text"])
        self.assertIn("Second paragraph", report["main_text"])

    def test_misnested_tags(self):
        html = "<p><b>Bold <i>and italic</b> still text</i> tail</p>"
        root = parse_html(html)
        self.assertIn("Bold and italic still text tail", root.text_content())

    def test_stray_end_tags_ignored(self):
        html = "</div></span><p>Surviving prose that is long enough to be kept here.</p>"
        self.assertIn("Surviving prose", analyze_page(html)["main_text"])

    def test_unclosed_table(self):
        html = "<table><tr><th>A<th>B<tr><td>1<td>2"
        report = analyze_page(html)
        self.assertEqual(report["tables"][0]["headers"], ["A", "B"])
        self.assertEqual(report["tables"][0]["rows"], [["1", "2"]])

    def test_garbage_input_does_not_raise(self):
        for junk in ["<<<>>>", "< p >", "\x00\x01binary", "<a href=", "plain text only"]:
            with self.subTest(junk=junk):
                report = analyze_page(junk)
                self.assertIn("main_text", report)
                self.assertIsInstance(sanitize_html(junk), str)

    def test_entities_decoded(self):
        root = parse_html("<p>Fish &amp; Chips &lt;tag&gt; &#169;</p>")
        self.assertEqual(root.text_content(), "Fish & Chips <tag> ©")

    def test_non_string_input_raises(self):
        with self.assertRaises(TypeError):
            parse_html(b"<p>bytes</p>")  # type: ignore[arg-type]


class TestTools(unittest.TestCase):
    def test_tool_catalogue_shape(self):
        tools = list_tools()
        self.assertGreaterEqual(len(tools), 8)
        for tool in tools:
            self.assertIn("name", tool)
            self.assertIn("description", tool)
            schema = tool["inputSchema"]
            self.assertEqual(schema["type"], "object")
            self.assertIn("html", schema["properties"])
            self.assertIn("html", schema["required"])

    def test_call_tool_dispatch(self):
        text = call_tool("extract_main_text", {"html": "<main><p>" + "word " * 20 + "</p></main>"})
        self.assertIn("word", text)
        tables = call_tool("extract_tables", {"html": "<table><tr><td>x</td></tr></table>"})
        self.assertEqual(tables[0]["rows"], [["x"]])

    def test_call_tool_errors(self):
        with self.assertRaises(ValueError):
            call_tool("no_such_tool", {"html": "<p>x</p>"})
        with self.assertRaises(ValueError):
            call_tool("extract_links", {})
        with self.assertRaises(ValueError):
            call_tool("extract_links", {"html": "<p>x</p>", "bogus": 1})
        with self.assertRaises(ValueError):
            call_tool("extract_links", {"html": 42})

    def test_analyze_page_combines_everything(self):
        html = (
            "<html><head><title>T</title></head><body><main>"
            "<h1>Heading</h1><p>" + "Prose sentence here. " * 5 + "</p>"
            "<table><tr><th>K</th></tr><tr><td>V</td></tr></table>"
            "<a href='/x'>link</a></main></body></html>"
        )
        report = analyze_page(html)
        self.assertEqual(report["metadata"]["title"], "T")
        self.assertEqual(report["tables"][0]["records"], [{"K": "V"}])
        self.assertEqual(report["link_stats"]["total"], 1)
        self.assertGreater(report["main_text_stats"]["words"], 0)


if __name__ == "__main__":
    unittest.main()
