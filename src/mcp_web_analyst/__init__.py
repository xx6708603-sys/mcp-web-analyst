"""mcp-web-analyst: offline HTML content analysis with MCP-style tools.

Zero dependencies — Python 3.11+ standard library only. Feed it an
HTML string; it never touches the network.

Quick start::

    from mcp_web_analyst import analyze_page, call_tool

    report = analyze_page(html, base_url="https://example.com/post")
    print(report["metadata"]["title"])
    print(report["main_text"])

    text = call_tool("extract_main_text", {"html": html})
"""

from .analyst import analyze_page
from .dom import Node, parse_html
from .extractor import extract_main_text, extract_paragraphs, word_count
from .metadata import classify_href, extract_links, extract_metadata
from .sanitize import sanitize_html, strip_dangerous
from .structure import heading_outline, inspect_structure, semantic_blocks, tag_statistics
from .tables import extract_tables
from .tools import TOOLS, call_tool, list_tools

__version__ = "0.1.0"

__all__ = [
    "Node",
    "TOOLS",
    "__version__",
    "analyze_page",
    "call_tool",
    "classify_href",
    "extract_links",
    "extract_main_text",
    "extract_metadata",
    "extract_paragraphs",
    "extract_tables",
    "heading_outline",
    "inspect_structure",
    "list_tools",
    "parse_html",
    "sanitize_html",
    "semantic_blocks",
    "strip_dangerous",
    "tag_statistics",
    "word_count",
]
