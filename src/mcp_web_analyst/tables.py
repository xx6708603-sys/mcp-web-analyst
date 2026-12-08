"""Convert HTML tables to structured data.

Handles ``<thead>``/``<th>`` header detection and simplified
``colspan``/``rowspan`` expansion: a spanned cell's value is repeated
across the grid positions it covers, so every row has the same width.
Nested tables are extracted as separate tables; rows belonging to a
nested table never leak into the outer one.
"""

from __future__ import annotations

from .dom import Node, parse_html


def _span(node: Node, attr: str) -> int:
    try:
        value = int(node.get(attr) or "1")
    except ValueError:
        return 1
    return max(1, min(value, 100))


def _own_rows(table: Node) -> list[Node]:
    """``<tr>`` descendants that belong to *this* table, not a nested one."""
    rows: list[Node] = []

    def walk(node: Node) -> None:
        for child in node.children:
            if child.tag == "table":
                continue
            if child.tag == "tr":
                rows.append(child)
            else:
                walk(child)

    walk(table)
    return rows


def _expand_grid(table: Node) -> tuple[list[list[str]], list[bool]]:
    """Return (grid, row_is_header) with spans expanded by repetition."""
    grid: list[list[str]] = []
    is_header_row: list[bool] = []
    # pending[row_index][col_index] = value carried down by rowspan
    pending: dict[int, dict[int, str]] = {}

    for row_idx, tr in enumerate(_own_rows(table)):
        cells = [c for c in tr.children if c.tag in ("td", "th")]
        row: list[str] = []
        col = 0
        carried = pending.pop(row_idx, {})
        for cell in cells:
            while col in carried:
                row.append(carried.pop(col))
                col += 1
            value = cell.text_content()
            colspan = _span(cell, "colspan")
            rowspan = _span(cell, "rowspan")
            for offset in range(colspan):
                row.append(value)
                for down in range(1, rowspan):
                    pending.setdefault(row_idx + down, {})[col + offset] = value
            col += colspan
        for col_idx in sorted(carried):
            while len(row) < col_idx:
                row.append("")
            row.append(carried[col_idx])
        grid.append(row)
        in_thead = _inside(tr, "thead", table)
        is_header_row.append(in_thead or (bool(cells) and all(c.tag == "th" for c in cells)))

    width = max((len(row) for row in grid), default=0)
    for row in grid:
        row.extend([""] * (width - len(row)))
    return grid, is_header_row


def _inside(node: Node, tag: str, stop: Node) -> bool:
    # We lack parent pointers; detect <thead> membership by identity
    # search from the table node.
    thead = stop.find("thead")
    if thead is None:
        return False
    return any(candidate is node for candidate in thead.iter("tr"))


def table_to_dict(table: Node, index: int = 0) -> dict:
    grid, is_header_row = _expand_grid(table)
    caption_node = table.find("caption")
    headers: list[str] = []
    rows = grid
    if grid and is_header_row and is_header_row[0]:
        headers = grid[0]
        rows = grid[1:]
    records: list[dict[str, str]] = []
    if headers:
        keys = _dedupe(headers)
        records = [dict(zip(keys, row)) for row in rows]
    return {
        "index": index,
        "caption": caption_node.text_content() if caption_node else "",
        "headers": headers,
        "rows": rows,
        "records": records,
        "row_count": len(rows),
        "column_count": len(grid[0]) if grid else 0,
    }


def _dedupe(headers: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    keys: list[str] = []
    for i, header in enumerate(headers):
        key = header or f"column_{i + 1}"
        if key in seen:
            seen[key] += 1
            key = f"{key}_{seen[key]}"
        else:
            seen[key] = 1
        keys.append(key)
    return keys


def extract_tables(html: str) -> list[dict]:
    """Extract every table in *html* as structured data."""
    root = parse_html(html)
    return tables_from_root(root)


def tables_from_root(root: Node) -> list[dict]:
    return [table_to_dict(table, i) for i, table in enumerate(root.find_all("table"))]
