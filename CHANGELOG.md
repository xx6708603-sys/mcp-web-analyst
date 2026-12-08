# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-08

### Added

- Tolerant DOM builder on `html.parser` with implied-end-tag handling
  (unclosed `td`/`tr`/`p`/`li` etc.), stray end-tag tolerance, and
  mis-nesting unwinding.
- Structure introspection: per-tag statistics, flat headings, nested
  heading outline, and semantic landmark blocks.
- Main-text extraction heuristic that removes navigation, ads,
  cookie banners, sidebars, and footers, scores candidate content
  roots by prose length and link density, and prefers
  `<main>`/`<article>` roots.
- Link extraction with classification (relative, absolute, fragment,
  email, phone, unsafe, ...) and string-only base-URL resolution.
- Metadata extraction: title, charset, lang, description, keywords,
  robots, viewport, canonical, favicon, Open Graph, Twitter cards,
  and `hreflang` alternates.
- Table extraction with `<thead>`/`<th>` header detection, caption
  support, simplified `colspan`/`rowspan` expansion, nested-table
  separation, and header-keyed records.
- HTML sanitizer with an element/attribute allowlist: strips
  `script`/`style`/`iframe`/form controls, `on*` handlers, inline
  styles, and unsafe URL schemes (including control-character
  obfuscated `javascript:`), plus a removal report.
- MCP-style tool catalogue (`list_tools`) and validated dispatch
  (`call_tool`) exposing nine tools with JSON-Schema `inputSchema`s.
- `analyze_page` one-call report combining all extractors over a
  single parse.
- 43 unit tests covering extraction, tables, sanitization, structure,
  metadata, malformed HTML, and the tool interface.
