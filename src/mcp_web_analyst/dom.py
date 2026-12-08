"""A small, tolerant DOM built on :mod:`html.parser` (stdlib only).

The tree builder never raises on malformed markup: unclosed tags are
closed implicitly at EOF, stray end tags are ignored, and mis-nested
tags are unwound to the nearest matching open element.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Iterator

VOID_ELEMENTS = frozenset(
    {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }
)

# Elements whose content is raw text (no child markup is meaningful).
RAW_TEXT_ELEMENTS = frozenset({"script", "style", "textarea", "title"})

# Block-level tags after which a word boundary is inserted in text output.
_BLOCK_BOUNDARY_TAGS = frozenset(
    {"address", "article", "aside", "blockquote", "br", "dd", "div", "dt",
     "figcaption", "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6",
     "header", "hr", "li", "main", "nav", "ol", "p", "pre", "section",
     "table", "td", "th", "tr", "ul"}
)

_WS_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Collapse runs of whitespace to single spaces and strip."""
    return _WS_RE.sub(" ", text).strip()


@dataclass
class Node:
    """One element (or the synthetic ``#document`` root) in the DOM."""

    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list["Node"] = field(default_factory=list)
    # Text chunks that appear directly inside this element, in order,
    # interleaved conceptually with children. ``_parts`` keeps the
    # full ordered sequence of (text | Node) for faithful text output.
    _parts: list[object] = field(default_factory=list, repr=False)

    # -- helpers -----------------------------------------------------
    def append_child(self, child: "Node") -> None:
        self.children.append(child)
        self._parts.append(child)

    def append_text(self, text: str) -> None:
        if text:
            self._parts.append(text)

    def get(self, name: str, default: str = "") -> str:
        return self.attrs.get(name.lower(), default)

    @property
    def classes(self) -> list[str]:
        return self.get("class").split()

    def iter(self, tag: str | None = None) -> Iterator["Node"]:
        """Yield descendants (depth-first), optionally filtered by tag."""
        for child in self.children:
            if tag is None or child.tag == tag:
                yield child
            yield from child.iter(tag)

    def find_all(self, tag: str) -> list["Node"]:
        return list(self.iter(tag))

    def find(self, tag: str) -> "Node | None":
        for node in self.iter(tag):
            return node
        return None

    def text_content(self, *, skip_tags: frozenset[str] = RAW_TEXT_ELEMENTS) -> str:
        """All descendant text, whitespace-normalized.

        ``script``/``style``/``textarea``/``title`` subtrees are skipped
        by default so extracted prose is never polluted by code.
        """
        chunks: list[str] = []
        self._collect_text(chunks, skip_tags)
        return normalize_text("".join(chunks))

    def _collect_text(self, chunks: list[str], skip_tags: frozenset[str]) -> None:
        for part in self._parts:
            if isinstance(part, str):
                chunks.append(part)
            elif isinstance(part, Node) and part.tag not in skip_tags:
                part._collect_text(chunks, skip_tags)
                if part.tag in _BLOCK_BOUNDARY_TAGS:
                    chunks.append(" ")

    def depth(self) -> int:
        if not self.children:
            return 1
        return 1 + max(child.depth() for child in self.children)


# Start tags that implicitly close an open sibling of the listed kinds
# (HTML's optional-end-tag rules, simplified): "<td>1<td>2" is two cells.
_BLOCK_CLOSES_P = frozenset(
    {"address", "article", "aside", "blockquote", "div", "dl", "fieldset",
     "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6",
     "header", "hr", "main", "nav", "ol", "p", "pre", "section", "table", "ul"}
)
_IMPLIED_CLOSE: dict[str, frozenset[str]] = {
    "td": frozenset({"td", "th"}),
    "th": frozenset({"td", "th"}),
    "tr": frozenset({"td", "th", "tr"}),
    "thead": frozenset({"td", "th", "tr", "thead", "tbody", "tfoot"}),
    "tbody": frozenset({"td", "th", "tr", "thead", "tbody", "tfoot"}),
    "tfoot": frozenset({"td", "th", "tr", "thead", "tbody", "tfoot"}),
    "li": frozenset({"li"}),
    "dt": frozenset({"dt", "dd"}),
    "dd": frozenset({"dt", "dd"}),
    "option": frozenset({"option"}),
}


class _TreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node(tag="#document")
        self._stack: list[Node] = [self.root]

    def _apply_implied_close(self, tag: str) -> None:
        closes = _IMPLIED_CLOSE.get(tag, frozenset())
        if tag in _BLOCK_CLOSES_P:
            closes = closes | {"p"}
        while len(self._stack) > 1 and self._stack[-1].tag in closes:
            self._stack.pop()

    # HTMLParser lowercases tag and attribute names already.
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._apply_implied_close(tag)
        node = Node(tag=tag, attrs={k: (v or "") for k, v in attrs})
        self._stack[-1].append_child(node)
        if tag not in VOID_ELEMENTS:
            self._stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = Node(tag=tag, attrs={k: (v or "") for k, v in attrs})
        self._stack[-1].append_child(node)

    def handle_endtag(self, tag: str) -> None:
        # Unwind to the nearest matching open element; ignore strays.
        for i in range(len(self._stack) - 1, 0, -1):
            if self._stack[i].tag == tag:
                del self._stack[i:]
                return

    def handle_data(self, data: str) -> None:
        self._stack[-1].append_text(data)

    def handle_comment(self, data: str) -> None:  # noqa: D102 - intentionally dropped
        pass

    def handle_decl(self, decl: str) -> None:  # noqa: D102 - doctype, dropped
        pass


def parse_html(html: str) -> Node:
    """Parse *html* into a :class:`Node` tree rooted at ``#document``.

    Never raises on malformed input; non-string input raises
    :class:`TypeError`.
    """
    if not isinstance(html, str):
        raise TypeError(f"html must be str, got {type(html).__name__}")
    builder = _TreeBuilder()
    builder.feed(html)
    builder.close()
    return builder.root
