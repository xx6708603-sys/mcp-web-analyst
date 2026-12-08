"""MCP-style tool definitions and dispatch.

Each tool is described the way a Model Context Protocol server
advertises it — ``name``, ``description``, and a JSON-Schema
``inputSchema`` — and :func:`call_tool` dispatches by name,
validating required arguments. All tools operate on HTML supplied
inline; none of them performs network I/O, which makes the set safe
to expose to an LLM agent as an offline page-understanding surface.
"""

from __future__ import annotations

from typing import Any, Callable

from .analyst import analyze_page
from .extractor import extract_main_text, extract_paragraphs
from .metadata import extract_links, extract_metadata
from .sanitize import sanitize_html, strip_dangerous
from .structure import inspect_structure
from .tables import extract_tables

_HTML_PROP = {
    "type": "string",
    "description": "Raw HTML document or fragment to analyze (offline; never fetched).",
}
_BASE_URL_PROP = {
    "type": "string",
    "description": "Optional base URL used only to resolve relative links as strings.",
    "default": "",
}


def _schema(properties: dict, required: list[str]) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


TOOLS: list[dict] = [
    {
        "name": "analyze_page",
        "description": "Full offline analysis of an HTML page: metadata, structure, main text, links, and tables.",
        "inputSchema": _schema({"html": _HTML_PROP, "base_url": _BASE_URL_PROP}, ["html"]),
    },
    {
        "name": "inspect_structure",
        "description": "Introspect HTML structure: per-tag counts, heading outline, and semantic landmark blocks.",
        "inputSchema": _schema({"html": _HTML_PROP}, ["html"]),
    },
    {
        "name": "extract_main_text",
        "description": "Extract readable article body text, removing navigation, ads, footers, and other boilerplate.",
        "inputSchema": _schema({"html": _HTML_PROP}, ["html"]),
    },
    {
        "name": "extract_paragraphs",
        "description": "Extract the main text as a list of blocks (headings, paragraphs, list items).",
        "inputSchema": _schema({"html": _HTML_PROP}, ["html"]),
    },
    {
        "name": "extract_links",
        "description": "Extract all hyperlinks with anchor text, classification, and optional base-URL resolution.",
        "inputSchema": _schema({"html": _HTML_PROP, "base_url": _BASE_URL_PROP}, ["html"]),
    },
    {
        "name": "extract_metadata",
        "description": "Extract title, meta tags, canonical URL, Open Graph / Twitter cards, and icon links.",
        "inputSchema": _schema({"html": _HTML_PROP}, ["html"]),
    },
    {
        "name": "extract_tables",
        "description": "Convert HTML tables to structured data with header detection and colspan/rowspan expansion.",
        "inputSchema": _schema({"html": _HTML_PROP}, ["html"]),
    },
    {
        "name": "sanitize_html",
        "description": "Strip scripts, event handlers, and unsafe URLs, returning injection-safe HTML.",
        "inputSchema": _schema({"html": _HTML_PROP}, ["html"]),
    },
    {
        "name": "strip_dangerous",
        "description": "Sanitize HTML and report how many elements, attributes, and URLs were removed.",
        "inputSchema": _schema({"html": _HTML_PROP}, ["html"]),
    },
]

_DISPATCH: dict[str, Callable[..., Any]] = {
    "analyze_page": analyze_page,
    "inspect_structure": inspect_structure,
    "extract_main_text": extract_main_text,
    "extract_paragraphs": extract_paragraphs,
    "extract_links": extract_links,
    "extract_metadata": extract_metadata,
    "extract_tables": extract_tables,
    "sanitize_html": sanitize_html,
    "strip_dangerous": strip_dangerous,
}


def list_tools() -> list[dict]:
    """Return the MCP-style tool catalogue (deep-copied schemas)."""
    import copy

    return copy.deepcopy(TOOLS)


def call_tool(name: str, arguments: dict | None = None) -> Any:
    """Invoke tool *name* with *arguments*, MCP ``tools/call`` style.

    Raises :class:`ValueError` for an unknown tool, a missing
    required argument, or an unexpected argument.
    """
    if name not in _DISPATCH:
        raise ValueError(f"unknown tool: {name!r} (available: {sorted(_DISPATCH)})")
    args = dict(arguments or {})
    spec = next(tool for tool in TOOLS if tool["name"] == name)
    schema = spec["inputSchema"]
    allowed = set(schema["properties"])
    for required in schema["required"]:
        if required not in args:
            raise ValueError(f"tool {name!r} missing required argument: {required}")
    unexpected = set(args) - allowed
    if unexpected:
        raise ValueError(f"tool {name!r} got unexpected arguments: {sorted(unexpected)}")
    if not isinstance(args.get("html"), str):
        raise ValueError(f"tool {name!r} argument 'html' must be a string")
    return _DISPATCH[name](**args)
