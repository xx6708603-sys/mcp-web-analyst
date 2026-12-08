import unittest

from mcp_web_analyst import classify_href, extract_links, extract_metadata, inspect_structure

PAGE = """
<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<title>Example &amp; Title</title>
<meta name="description" content="A test page">
<meta name="keywords" content="test, example">
<meta property="og:title" content="OG Title">
<meta name="twitter:card" content="summary">
<link rel="canonical" href="https://example.com/page">
<link rel="icon" href="/favicon.ico">
<base href="https://example.com/blog/">
</head><body>
<h1>Main Heading</h1>
<h2>Section One</h2><p>para</p>
<h3>Subsection</h3>
<h2>Section Two</h2>
<a href="post-1">Relative post</a>
<a href="https://other.example/x" rel="nofollow">External</a>
<a href="#top">Top</a>
<a href="mailto:a@example.com">Mail</a>
<a href="javascript:void(0)">Bad</a>
</body></html>
"""


class TestStructure(unittest.TestCase):
    def test_tag_statistics(self):
        report = inspect_structure(PAGE)
        self.assertEqual(report["tags"]["counts"]["h2"], 2)
        self.assertEqual(report["tags"]["counts"]["a"], 5)
        self.assertGreater(report["tags"]["total_elements"], 10)

    def test_heading_outline_nesting(self):
        outline = inspect_structure(PAGE)["outline"]
        self.assertEqual(len(outline), 1)
        self.assertEqual(outline[0]["text"], "Main Heading")
        sections = outline[0]["children"]
        self.assertEqual([s["text"] for s in sections], ["Section One", "Section Two"])
        self.assertEqual(sections[0]["children"][0]["text"], "Subsection")

    def test_flat_headings(self):
        headings = inspect_structure(PAGE)["headings"]
        self.assertEqual([h["level"] for h in headings], [1, 2, 3, 2])

    def test_semantic_blocks(self):
        html = "<body><main><p>x</p></main><footer><p>y</p></footer></body>"
        blocks = inspect_structure(html)["semantic_blocks"]
        self.assertEqual(blocks["main"]["count"], 1)
        self.assertEqual(blocks["footer"]["count"], 1)


class TestMetadata(unittest.TestCase):
    def test_metadata_fields(self):
        meta = extract_metadata(PAGE)
        self.assertEqual(meta["title"], "Example & Title")
        self.assertEqual(meta["lang"], "en")
        self.assertEqual(meta["charset"], "utf-8")
        self.assertEqual(meta["description"], "A test page")
        self.assertEqual(meta["canonical"], "https://example.com/page")
        self.assertEqual(meta["favicon"], "/favicon.ico")
        self.assertEqual(meta["open_graph"]["og:title"], "OG Title")
        self.assertEqual(meta["twitter"]["twitter:card"], "summary")

    def test_missing_metadata_defaults(self):
        meta = extract_metadata("<p>bare</p>")
        self.assertEqual(meta["title"], "")
        self.assertEqual(meta["canonical"], "")
        self.assertEqual(meta["meta"], {})


class TestLinks(unittest.TestCase):
    def test_link_extraction_and_base_resolution(self):
        links = extract_links(PAGE)
        by_text = {link["text"]: link for link in links}
        self.assertEqual(by_text["Relative post"]["resolved_url"], "https://example.com/blog/post-1")
        self.assertEqual(by_text["Relative post"]["kind"], "relative")
        self.assertEqual(by_text["External"]["kind"], "absolute")
        self.assertTrue(by_text["External"]["is_external"])
        self.assertEqual(by_text["External"]["rel"], "nofollow")
        self.assertEqual(by_text["Top"]["kind"], "fragment")
        self.assertEqual(by_text["Mail"]["kind"], "email")
        self.assertEqual(by_text["Bad"]["kind"], "unsafe")

    def test_explicit_base_url_wins(self):
        links = extract_links('<a href="x.html">x</a>', base_url="https://a.example/dir/")
        self.assertEqual(links[0]["resolved_url"], "https://a.example/dir/x.html")

    def test_classify_href(self):
        self.assertEqual(classify_href(""), "empty")
        self.assertEqual(classify_href("tel:+123"), "phone")
        self.assertEqual(classify_href("//cdn.example/x"), "protocol_relative")
        self.assertEqual(classify_href("data:text/html;base64,xx"), "unsafe")
        self.assertEqual(classify_href("/absolute/path"), "relative")


if __name__ == "__main__":
    unittest.main()
