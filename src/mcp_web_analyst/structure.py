"""HTML structure introspection: tag statistics, headings, landmarks."""

from __future__ import annotations

from collections import Counter

from .dom import Node, parse_html

SEMANTIC_TAGS = (
    "header", "nav", "main", "article", "section", "aside", "footer",
    "figure", "figcaption", "table", "form", "address", "details",
    "summary", "blockquote", "pre", "code",
)

HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")


def tag_statistics(root: Node) -> dict:
    """Count elements per tag name (descending frequency, then name)."""
    counts = Counter(node.tag for node in root.iter())
    return {
        "total_elements": sum(counts.values()),
        "unique_tags": len(counts),
        "max_depth": root.depth(),
        "counts": dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


def heading_outline(root: Node) -> list[dict]:
    """Flat heading list plus a nested outline tree.

    Returns a list of ``{"level", "text", "children"}`` nodes in
    document order, nested by heading level. A heading nests under
    the nearest preceding heading of a strictly higher rank (lower
    number); skipped levels (h1 -> h3) nest directly.
    """
    flat = [
        {"level": int(node.tag[1]), "text": node.text_content()}
        for node in root.iter()
        if node.tag in HEADING_TAGS
    ]
    outline: list[dict] = []
    stack: list[dict] = []
    for item in flat:
        entry = {**item, "children": []}
        while stack and stack[-1]["level"] >= entry["level"]:
            stack.pop()
        if stack:
            stack[-1]["children"].append(entry)
        else:
            outline.append(entry)
        stack.append(entry)
    return outline


def flat_headings(root: Node) -> list[dict]:
    return [
        {"level": int(node.tag[1]), "text": node.text_content()}
        for node in root.iter()
        if node.tag in HEADING_TAGS
    ]


def semantic_blocks(root: Node) -> dict:
    """Counts and previews of semantic landmark elements."""
    blocks: dict[str, dict] = {}
    for tag in SEMANTIC_TAGS:
        nodes = root.find_all(tag)
        if not nodes:
            continue
        blocks[tag] = {
            "count": len(nodes),
            "previews": [
                {
                    "text_preview": node.text_content()[:120],
                    "char_count": len(node.text_content()),
                }
                for node in nodes[:5]
            ],
        }
    return blocks


def inspect_structure(html: str) -> dict:
    """Full structural report for an HTML document or fragment."""
    root = parse_html(html)
    return {
        "tags": tag_statistics(root),
        "headings": flat_headings(root),
        "outline": heading_outline(root),
        "semantic_blocks": semantic_blocks(root),
    }
