"""One-call page analysis combining every extractor."""

from __future__ import annotations

from .dom import parse_html
from .extractor import main_text_from_root, word_count
from .metadata import links_from_root, metadata_from_root
from .structure import flat_headings, heading_outline, semantic_blocks, tag_statistics
from .tables import tables_from_root


def analyze_page(html: str, base_url: str = "") -> dict:
    """Run the full offline analysis over an HTML string.

    The document is parsed once and every extractor shares the tree.
    No network access is performed; *base_url* is used only to
    resolve relative links as strings.
    """
    root = parse_html(html)
    main_text = main_text_from_root(root)
    links = links_from_root(root, base_url=base_url)
    tables = tables_from_root(root)
    return {
        "metadata": metadata_from_root(root),
        "structure": {
            "tags": tag_statistics(root),
            "headings": flat_headings(root),
            "outline": heading_outline(root),
            "semantic_blocks": semantic_blocks(root),
        },
        "main_text": main_text,
        "main_text_stats": {
            "characters": len(main_text),
            "words": word_count(main_text),
            "paragraphs": len([b for b in main_text.split("\n\n") if b.strip()]),
        },
        "links": links,
        "link_stats": {
            "total": len(links),
            "unsafe": sum(1 for link in links if link["kind"] == "unsafe"),
            "external": sum(1 for link in links if link["is_external"]),
        },
        "tables": tables,
    }
