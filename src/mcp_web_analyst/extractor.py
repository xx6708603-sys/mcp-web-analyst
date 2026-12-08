"""Main-content (article body) extraction with boilerplate removal.

Heuristic, in order:

1. Drop subtrees that are almost never prose: ``script``/``style``
   and friends, semantic chrome (``nav``/``footer``/``aside``/``form``),
   and any element whose class/id smells like navigation, ads,
   cookie banners, sharing widgets, or related-content rails.
2. Pick the best content root: a ``<main>``/``<article>`` with
   substantial prose wins; otherwise the ``div``/``section`` with the
   highest score ``text_length * (1 - link_density)``, with a bonus
   for paragraph density and a penalty for very short blocks.
3. Emit the prose blocks (headings, paragraphs, list items,
   blockquotes, ``pre``) inside the chosen root in document order,
   skipping one-line link lists and other low-signal fragments.
"""

from __future__ import annotations

import re

from .dom import Node, normalize_text, parse_html

_DROP_TAGS = frozenset(
    {
        "script", "style", "noscript", "iframe", "svg", "canvas",
        "nav", "footer", "aside", "form", "button", "select",
        "textarea", "input", "header",
    }
)

_BOILERPLATE_RE = re.compile(
    r"(nav|menu|sidebar|side-bar|footer|header|masthead|advert|adsense|"
    r"\bads?\b|banner|cookie|popup|modal|newsletter|subscribe|social|"
    r"share|sharing|related|recommend|promo|breadcrumb|pagination|"
    r"comment|toolbar|widget|skip-link)",
    re.IGNORECASE,
)

_BLOCK_TAGS = frozenset(
    {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote", "pre", "figcaption"}
)

_MIN_BLOCK_CHARS = 25
_MIN_SHORT_BLOCK_CHARS = 3  # headings may legitimately be short


def _is_boilerplate(node: Node) -> bool:
    if node.tag in _DROP_TAGS:
        return True
    marker = f"{node.get('id')} {node.get('class')} {node.get('role')}"
    return bool(_BOILERPLATE_RE.search(marker))


def _link_density(node: Node) -> float:
    total = len(node.text_content())
    if total == 0:
        return 0.0
    link_text = sum(len(a.text_content()) for a in node.find_all("a"))
    return link_text / total


def _score(node: Node) -> float:
    text = node.text_content()
    length = len(text)
    if length == 0:
        return 0.0
    paragraphs = [p for p in node.find_all("p") if len(p.text_content()) >= _MIN_BLOCK_CHARS]
    para_chars = sum(len(p.text_content()) for p in paragraphs)
    density = _link_density(node)
    score = length * (1.0 - density) ** 2 + para_chars * 0.5
    if node.tag in ("article", "main"):
        score *= 1.5
    return score


def _best_root(root: Node) -> Node:
    body = root.find("body") or root
    candidates: list[Node] = []
    for tag in ("main", "article"):
        candidates.extend(body.find_all(tag))
    scored = [(node, _score(node)) for node in candidates]
    scored = [(n, s) for n, s in scored if s > 0]
    if scored:
        best, best_score = max(scored, key=lambda pair: pair[1])
        body_score = _score(body)
        # Prefer the semantic root unless it holds only a sliver of
        # the page's prose (e.g. a teaser <article> in a listing).
        if best_score >= 0.3 * max(body_score, 1.0):
            return best
    blocks = [
        node
        for node in body.iter()
        if node.tag in ("div", "section") and not _is_boilerplate(node)
    ]
    if blocks:
        best = max(blocks, key=_score)
        if _score(best) > 0:
            return best
    return body


def _collect_blocks(node: Node, out: list[str], inside_dropped: bool = False) -> None:
    dropped = inside_dropped or _is_boilerplate(node)
    if not dropped and node.tag in _BLOCK_TAGS:
        text = node.text_content()
        min_len = _MIN_SHORT_BLOCK_CHARS if node.tag.startswith("h") else _MIN_BLOCK_CHARS
        if len(text) >= min_len and _link_density(node) < 0.6:
            out.append(text)
            return  # children already folded into this block's text
    for child in node.children:
        _collect_blocks(child, out, dropped)


def extract_main_text(html: str) -> str:
    """Extract the readable main text of a page, blocks joined by blank lines."""
    root = parse_html(html)
    return main_text_from_root(root)


def main_text_from_root(root: Node) -> str:
    best = _best_root(root)
    blocks: list[str] = []
    _collect_blocks(best, blocks)
    if not blocks:
        # Fallback: whole-body prose with boilerplate subtrees pruned.
        body = root.find("body") or root
        fallback: list[str] = []
        _collect_blocks(body, fallback)
        if fallback:
            return "\n\n".join(fallback)
        text = normalize_text(body.text_content())
        return text
    return "\n\n".join(blocks)


def extract_paragraphs(html: str) -> list[str]:
    """Main-text blocks as a list (paragraphs, headings, list items)."""
    text = extract_main_text(html)
    return [block for block in text.split("\n\n") if block.strip()]


def word_count(text: str) -> int:
    return len(text.split())
