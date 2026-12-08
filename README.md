# mcp-web-analyst

Offline HTML content analysis for LLM agents, exposed through
MCP-style tools. Feed it an HTML string; it never touches the
network. Built entirely on the Python 3.11+ standard library
(`html.parser`, `urllib.parse`, `re`) — zero dependencies.

## Features

- **Structure introspection** — per-tag counts, heading hierarchy
  (flat list + nested outline), and semantic landmark blocks
  (`header`, `nav`, `main`, `article`, `section`, `aside`, `footer`, ...).
- **Main-text extraction** — a readability-style heuristic that drops
  navigation, ads, cookie banners, sidebars, and footers, then scores
  candidate roots by prose length and link density, preferring
  `<main>`/`<article>` when they hold the bulk of the prose.
- **Links & metadata** — every `<a href>` classified (relative,
  absolute, fragment, email, phone, unsafe, ...) with string-only
  base-URL resolution; title, charset, lang, description, canonical,
  favicon, Open Graph, Twitter cards, and `hreflang` alternates.
- **Tables as data** — header detection (`<thead>`/`<th>`), captions,
  simplified `colspan`/`rowspan` expansion, nested-table separation,
  and header-keyed `records`.
- **Injection defense** — an allowlist sanitizer that removes
  `script`/`style`/`iframe`/form controls, `on*` event attributes,
  inline styles, and unsafe URL schemes (`javascript:`, `vbscript:`,
  `data:text/html`), including control-character-obfuscated variants.
- **Malformed-HTML tolerance** — unclosed tags, optional end tags
  (`<td>1<td>2`), stray end tags, and mis-nested markup never raise.
- **MCP-style tool interface** — `list_tools()` returns tool
  definitions with JSON-Schema `inputSchema`s; `call_tool()` dispatches
  with argument validation, mirroring an MCP `tools/call` surface.

## Installation

Requires Python 3.11 or newer. No third-party packages.

```bash
pip install .
```

Or run straight from a checkout without installing:

```bash
PYTHONPATH=src python3 examples/demo.py
```

## Quick start

```python
from mcp_web_analyst import analyze_page, call_tool, list_tools

html = open("page.html", encoding="utf-8").read()

report = analyze_page(html, base_url="https://example.com/post")
print(report["metadata"]["title"])
print(report["main_text"])
print(report["tables"][0]["records"])

# MCP-style dispatch
text = call_tool("extract_main_text", {"html": html})
safe = call_tool("sanitize_html", {"html": html})
print([tool["name"] for tool in list_tools()])
```

## Example output

Real output of `PYTHONPATH=src python3 examples/demo.py`:

```text
== Metadata ==
{
  "title": "City Approves Night Bus Pilot",
  "description": "The city council voted to fund a six-month night bus pilot.",
  "canonical": "https://example.com/news/night-bus-pilot"
}

== Headings ==
h1: City Approves Night Bus Pilot
h2: Pilot routes

== Main text ==
City Approves Night Bus Pilot

The city council voted on Tuesday to fund a six-month night bus pilot, giving shift workers a safe way home after midnight for the first time in the city's history.

Transit officials said the pilot will run on three routes, with buses every thirty minutes between midnight and 5 a.m. Ridership and safety data will be published monthly.

Pilot routes

Read the full plan or the regional FAQ.

== Tables ==
[
  {
    "Route": "N1",
    "Corridor": "Downtown - Airport",
    "Frequency": "30 min"
  },
  {
    "Route": "N2",
    "Corridor": "Harbor - University",
    "Frequency": "30 min"
  }
]

== Links ==
- 'Home' -> https://example.com/ (relative)
- 'News' -> https://example.com/news (relative)
- 'full plan' -> https://example.com/docs/night-bus-plan.pdf (relative)
- 'regional FAQ' -> https://transit.example.org/faq (absolute)

== Sanitized fragment ==
<p>Hello <a>world</a></p>

== Available tools ==
- analyze_page: Full offline analysis of an HTML page: metadata, structure, main text, links, and tables.
- inspect_structure: Introspect HTML structure: per-tag counts, heading outline, and semantic landmark blocks.
- extract_main_text: Extract readable article body text, removing navigation, ads, footers, and other boilerplate.
- extract_paragraphs: Extract the main text as a list of blocks (headings, paragraphs, list items).
- extract_links: Extract all hyperlinks with anchor text, classification, and optional base-URL resolution.
- extract_metadata: Extract title, meta tags, canonical URL, Open Graph / Twitter cards, and icon links.
- extract_tables: Convert HTML tables to structured data with header detection and colspan/rowspan expansion.
- sanitize_html: Strip scripts, event handlers, and unsafe URLs, returning injection-safe HTML.
- strip_dangerous: Sanitize HTML and report how many elements, attributes, and URLs were removed.
```

## Tools

| Tool | Description |
| --- | --- |
| `analyze_page` | Full report: metadata, structure, main text, links, tables (one parse). |
| `inspect_structure` | Tag counts, headings, outline, semantic blocks. |
| `extract_main_text` | Readable article body, boilerplate removed. |
| `extract_paragraphs` | Main text as a list of blocks. |
| `extract_links` | Hyperlinks with classification and base-URL resolution. |
| `extract_metadata` | Title, meta tags, canonical, Open Graph / Twitter cards. |
| `extract_tables` | Tables as headers/rows/records with span expansion. |
| `sanitize_html` | Injection-safe HTML via allowlist rebuild. |
| `strip_dangerous` | Sanitized HTML plus a removal report. |

Each tool takes an `html` string; `analyze_page` and `extract_links`
also accept an optional `base_url`. `call_tool` raises `ValueError`
for unknown tools, missing required arguments, unexpected arguments,
or a non-string `html`.

## Design notes

- **Offline by construction.** No module imports a networking
  library; URL handling is `urllib.parse` string manipulation only.
  That makes the tool set safe to hand to an LLM agent: the agent can
  reason about pages it already has, but cannot use this library to
  fetch anything.
- **One tolerant parse.** A small DOM builder on `html.parser`
  applies HTML's optional-end-tag rules (a new `<td>` closes the
  previous cell, block starts close an open `<p>`, ...), ignores stray
  end tags, and unwinds mis-nested tags to the nearest matching open
  element. Every extractor shares the resulting tree.
- **Extraction scoring.** Boilerplate subtrees are pruned by tag
  (`nav`, `footer`, `aside`, `form`, ...) and by class/id/role
  markers (`cookie`, `advert`, `sidebar`, `related`, ...). Candidate
  roots score `text_length * (1 - link_density)^2 + paragraph_bonus`,
  with a 1.5x bonus for `<main>`/`<article>`; prose blocks under 25
  characters or with link density above 0.6 are skipped.
- **Table spans.** `colspan`/`rowspan` are expanded by repeating the
  cell value across the covered grid positions, so every row has the
  same width and `records` align with `headers`. Duplicate headers
  are de-duplicated (`X`, `X_2`, ...) in `records` only.
- **Sanitizer scope.** The sanitizer rebuilds markup from the tree
  with element/attribute allowlists and escapes all output. It is a
  conservative cleaner for analysis pipelines, not a substitute for a
  browser-grade XSS filter when rendering arbitrary user HTML.

## Tests

43 unit tests (stdlib `unittest`, no test dependencies) cover main-text
extraction, table parsing and spans, script/event/URL stripping,
structure and metadata, malformed HTML (unclosed and mis-nested tags,
garbage input), and the tool dispatch contract:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Project layout

```text
src/mcp_web_analyst/
  dom.py         tolerant DOM builder (html.parser)
  structure.py   tag stats, heading outline, semantic blocks
  extractor.py   main-text heuristic
  metadata.py    links + metadata
  tables.py      table -> structured data
  sanitize.py    allowlist HTML sanitizer
  analyst.py     analyze_page one-call report
  tools.py       MCP-style catalogue + call_tool dispatch
tests/           unittest suites
examples/demo.py runnable offline demo
```

## License

MIT — see [LICENSE](LICENSE).
