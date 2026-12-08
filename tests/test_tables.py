import unittest

from mcp_web_analyst import extract_tables

SIMPLE = """
<table>
<caption>Quarterly revenue</caption>
<thead><tr><th>Quarter</th><th>Revenue</th><th>Growth</th></tr></thead>
<tbody>
<tr><td>Q1</td><td>120</td><td>+5%</td></tr>
<tr><td>Q2</td><td>135</td><td>+12%</td></tr>
</tbody></table>
"""

SPANS = """
<table>
<tr><th>Region</th><th>Product</th><th>Units</th></tr>
<tr><td rowspan="2">North</td><td>Apples</td><td>10</td></tr>
<tr><td>Pears</td><td>7</td></tr>
<tr><td colspan="2">South total</td><td>42</td></tr>
</table>
"""

NO_HEADER = """
<table>
<tr><td>a</td><td>b</td></tr>
<tr><td>c</td><td>d</td></tr>
</table>
"""

NESTED = """
<table><tr><th>Outer</th></tr>
<tr><td><table><tr><td>inner</td></tr></table></td></tr></table>
"""


class TestTables(unittest.TestCase):
    def test_headers_and_records(self):
        (table,) = extract_tables(SIMPLE)
        self.assertEqual(table["headers"], ["Quarter", "Revenue", "Growth"])
        self.assertEqual(table["caption"], "Quarterly revenue")
        self.assertEqual(table["row_count"], 2)
        self.assertEqual(table["column_count"], 3)
        self.assertEqual(
            table["records"][0],
            {"Quarter": "Q1", "Revenue": "120", "Growth": "+5%"},
        )

    def test_colspan_rowspan_expansion(self):
        (table,) = extract_tables(SPANS)
        self.assertEqual(table["headers"], ["Region", "Product", "Units"])
        self.assertEqual(table["rows"][0], ["North", "Apples", "10"])
        self.assertEqual(table["rows"][1], ["North", "Pears", "7"])  # rowspan carried
        self.assertEqual(table["rows"][2], ["South total", "South total", "42"])  # colspan repeated

    def test_no_header_row(self):
        (table,) = extract_tables(NO_HEADER)
        self.assertEqual(table["headers"], [])
        self.assertEqual(table["rows"], [["a", "b"], ["c", "d"]])
        self.assertEqual(table["records"], [])

    def test_nested_tables_separate(self):
        tables = extract_tables(NESTED)
        self.assertEqual(len(tables), 2)
        self.assertEqual(tables[0]["headers"], ["Outer"])
        self.assertEqual(tables[1]["rows"], [["inner"]])

    def test_no_tables(self):
        self.assertEqual(extract_tables("<p>no tables here</p>"), [])

    def test_ragged_rows_padded(self):
        html = "<table><tr><th>A</th><th>B</th></tr><tr><td>only</td></tr></table>"
        (table,) = extract_tables(html)
        self.assertEqual(table["rows"], [["only", ""]])

    def test_duplicate_headers_deduped_in_records(self):
        html = (
            "<table><tr><th>X</th><th>X</th></tr>"
            "<tr><td>1</td><td>2</td></tr></table>"
        )
        (table,) = extract_tables(html)
        self.assertEqual(table["records"], [{"X": "1", "X_2": "2"}])


if __name__ == "__main__":
    unittest.main()
