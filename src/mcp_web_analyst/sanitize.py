"""Injection-safe HTML sanitization.

Rebuilds markup from the parsed tree using an allowlist:

* dangerous elements (``script``, ``style``, ``iframe``, ``object``,
  ``embed``, ``form`` controls, ``link``/``meta`` refresh, ...) are
  removed with their subtrees;
* event-handler attributes (``on*``), ``style``, and other
  non-allowlisted attributes are stripped;
* URL attributes with unsafe schemes (``javascript:``, ``vbscript:``,
  ``data:text/html``) are dropped;
* all text and attribute values are escaped on output.

This is a conservative cleaner for analysis pipelines, not a
browser-grade XSS filter for arbitrary user HTML rendering.
"""

from __future__ import annotations

import html as _html
import re

from .dom import VOID_ELEMENTS, Node, parse_html

ALLOWED_TAGS = frozenset(
    {
        "a", "abbr", "article", "aside", "b", "blockquote", "br",
        "caption", "cite", "code", "dd", "div", "dl", "dt", "em",
        "figcaption", "figure", "footer", "h1", "h2", "h3", "h4",
        "h5", "h6", "header", "hr", "i", "img", "li", "main", "ol",
        "p", "pre", "section", "small", "span", "strong", "sub",
        "sup", "table", "tbody", "td", "tfoot", "th", "thead",
        "time", "tr", "u", "ul",
    }
)

# Removed together with their entire subtree.
DROP_WITH_CONTENT = frozenset(
    {
        "script", "style", "iframe", "object", "embed", "form",
        "input", "button", "select", "textarea", "link", "meta",
        "base", "title", "head", "noscript", "svg", "math", "video",
        "audio", "source", "canvas", "template",
    }
)

ALLOWED_ATTRS: dict[str, frozenset[str]] = {
    "a": frozenset({"href", "title", "rel"}),
    "img": frozenset({"src", "alt", "title", "width", "height"}),
    "td": frozenset({"colspan", "rowspan"}),
    "th": frozenset({"colspan", "rowspan", "scope"}),
    "time": frozenset({"datetime"}),
    "blockquote": frozenset({"cite"}),
    "ol": frozenset({"start"}),
    "li": frozenset({"value"}),
}
_GLOBAL_ATTRS = frozenset({"class", "id", "lang", "dir"})

_URL_ATTRS = frozenset({"href", "src", "cite"})
_UNSAFE_URL_RE = re.compile(r"^\s*(javascript|vbscript|data\s*:\s*text/html)\s*:", re.IGNORECASE)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x20\x7f]")


def _safe_url(value: str) -> bool:
    # Browsers ignore embedded control chars/whitespace in schemes,
    # e.g. "java\tscript:" — check the compacted form too.
    compacted = _CONTROL_CHARS_RE.sub("", value)
    return not _UNSAFE_URL_RE.match(compacted)


def _render_attrs(node: Node) -> str:
    allowed = ALLOWED_ATTRS.get(node.tag, frozenset()) | _GLOBAL_ATTRS
    parts: list[str] = []
    for name in sorted(node.attrs):
        value = node.attrs[name]
        if name.startswith("on") or name == "style":
            continue
        if name not in allowed:
            continue
        if name in _URL_ATTRS and not _safe_url(value):
            continue
        parts.append(f' {name}="{_html.escape(value, quote=True)}"')
    return "".join(parts)


def _render(node: Node, out: list[str]) -> None:
    if node.tag in DROP_WITH_CONTENT:
        return
    if node.tag == "#document":
        for part in node._parts:
            if isinstance(part, str):
                out.append(_html.escape(part))
            else:
                _render(part, out)
        return
    if node.tag not in ALLOWED_TAGS:
        # Unwrap unknown tags: keep their (sanitized) children/text.
        for part in node._parts:
            if isinstance(part, str):
                out.append(_html.escape(part))
            else:
                _render(part, out)
        return
    out.append(f"<{node.tag}{_render_attrs(node)}>")
    if node.tag in VOID_ELEMENTS:
        return
    for part in node._parts:
        if isinstance(part, str):
            out.append(_html.escape(part))
        else:
            _render(part, out)
    out.append(f"</{node.tag}>")


def sanitize_html(html: str) -> str:
    """Return a sanitized HTML string (body content, no ``<head>``)."""
    root = parse_html(html)
    out: list[str] = []
    _render(root, out)
    return "".join(out).strip()


def strip_dangerous(html: str) -> dict:
    """Sanitize and report what was removed (counts by category)."""
    root = parse_html(html)
    report = {"removed_elements": 0, "removed_attributes": 0, "removed_urls": 0}
    for node in root.iter():
        if node.tag in DROP_WITH_CONTENT:
            report["removed_elements"] += 1
            continue
        allowed = ALLOWED_ATTRS.get(node.tag, frozenset()) | _GLOBAL_ATTRS
        for name, value in node.attrs.items():
            if name.startswith("on") or name == "style" or name not in allowed:
                report["removed_attributes"] += 1
            elif name in _URL_ATTRS and not _safe_url(value):
                report["removed_urls"] += 1
    return {"html": sanitize_html(html), "report": report}
