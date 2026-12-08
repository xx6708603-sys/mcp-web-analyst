"""Link and metadata extraction (title, meta tags, canonical, ...)."""

from __future__ import annotations

from urllib.parse import urljoin, urlparse

from .dom import Node, parse_html

_UNSAFE_SCHEMES = ("javascript:", "vbscript:", "data:text/html")


def classify_href(href: str) -> str:
    """Classify an ``href`` value without fetching anything."""
    value = href.strip()
    if not value:
        return "empty"
    lowered = value.lower()
    if lowered.startswith(_UNSAFE_SCHEMES):
        return "unsafe"
    if value.startswith("#"):
        return "fragment"
    if lowered.startswith("mailto:"):
        return "email"
    if lowered.startswith("tel:"):
        return "phone"
    scheme = urlparse(value).scheme.lower()
    if scheme in ("http", "https"):
        return "absolute"
    if value.startswith("//"):
        return "protocol_relative"
    if scheme:
        return "other_scheme"
    return "relative"


def extract_links(html: str, base_url: str = "") -> list[dict]:
    """Extract every ``<a href>`` with anchor text and classification.

    Relative URLs are resolved against *base_url* (or a document
    ``<base href>``) with :func:`urllib.parse.urljoin` — purely
    string manipulation, no network access. Unsafe schemes
    (``javascript:`` etc.) are flagged, never resolved.
    """
    root = parse_html(html)
    return links_from_root(root, base_url=base_url)


def links_from_root(root: Node, base_url: str = "") -> list[dict]:
    effective_base = base_url
    if not effective_base:
        base_node = root.find("base")
        if base_node is not None:
            effective_base = base_node.get("href").strip()
    links: list[dict] = []
    for node in root.find_all("a"):
        href = node.get("href").strip()
        kind = classify_href(href)
        resolved = href
        if effective_base and kind in ("relative", "protocol_relative", "fragment"):
            resolved = urljoin(effective_base, href)
        links.append(
            {
                "href": href,
                "resolved_url": resolved,
                "text": node.text_content(),
                "kind": kind,
                "rel": node.get("rel"),
                "title": node.get("title"),
                "is_external": _is_external(resolved, effective_base),
            }
        )
    return links


def _is_external(url: str, base_url: str) -> bool:
    if not base_url:
        return False
    host = urlparse(url).netloc
    base_host = urlparse(base_url).netloc
    return bool(host and base_host and host != base_host)


def extract_metadata(html: str) -> dict:
    """Extract document metadata: title, meta tags, canonical, icons."""
    root = parse_html(html)
    return metadata_from_root(root)


def metadata_from_root(root: Node) -> dict:
    title_node = root.find("title")
    html_node = root.find("html")

    meta: dict[str, str] = {}
    open_graph: dict[str, str] = {}
    twitter: dict[str, str] = {}
    charset = ""
    for node in root.find_all("meta"):
        if node.get("charset"):
            charset = node.get("charset")
        key = (node.get("name") or node.get("property") or node.get("http-equiv")).strip()
        content = node.get("content")
        if not key:
            continue
        if key.startswith("og:"):
            open_graph[key] = content
        elif key.startswith("twitter:"):
            twitter[key] = content
        else:
            meta[key] = content

    canonical = ""
    favicon = ""
    alternates: list[dict] = []
    for node in root.find_all("link"):
        rel = node.get("rel").lower()
        href = node.get("href")
        if rel == "canonical":
            canonical = href
        elif "icon" in rel and not favicon:
            favicon = href
        elif rel == "alternate":
            alternates.append(
                {"href": href, "hreflang": node.get("hreflang"), "type": node.get("type")}
            )

    return {
        "title": title_node.text_content(skip_tags=frozenset()) if title_node else "",
        "lang": html_node.get("lang") if html_node else "",
        "charset": charset,
        "description": meta.get("description", ""),
        "keywords": meta.get("keywords", ""),
        "robots": meta.get("robots", ""),
        "viewport": meta.get("viewport", ""),
        "canonical": canonical,
        "favicon": favicon,
        "meta": meta,
        "open_graph": open_graph,
        "twitter": twitter,
        "alternates": alternates,
    }
