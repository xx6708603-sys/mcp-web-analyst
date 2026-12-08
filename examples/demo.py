"""Demo: analyze a small sample page entirely offline.

Run from the repository root:

    PYTHONPATH=src python3 examples/demo.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mcp_web_analyst import analyze_page, call_tool, list_tools  # noqa: E402

SAMPLE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>City Approves Night Bus Pilot</title>
  <meta name="description" content="The city council voted to fund a six-month night bus pilot.">
  <link rel="canonical" href="https://example.com/news/night-bus-pilot">
</head>
<body>
  <nav class="site-nav"><a href="/">Home</a> <a href="/news">News</a></nav>
  <main>
    <article>
      <h1>City Approves Night Bus Pilot</h1>
      <p>The city council voted on Tuesday to fund a six-month night bus
      pilot, giving shift workers a safe way home after midnight for the
      first time in the city's history.</p>
      <p>Transit officials said the pilot will run on three routes, with
      buses every thirty minutes between midnight and 5 a.m. Ridership
      and safety data will be published monthly.</p>
      <h2>Pilot routes</h2>
      <table>
        <tr><th>Route</th><th>Corridor</th><th>Frequency</th></tr>
        <tr><td>N1</td><td>Downtown - Airport</td><td>30 min</td></tr>
        <tr><td>N2</td><td>Harbor - University</td><td>30 min</td></tr>
      </table>
      <p>Read the <a href="/docs/night-bus-plan.pdf">full plan</a> or the
      <a href="https://transit.example.org/faq">regional FAQ</a>.</p>
    </article>
  </main>
  <footer><p>Copyright 2026 Example Gazette</p></footer>
  <script>console.log("tracker")</script>
</body>
</html>
"""


def main() -> None:
    report = analyze_page(SAMPLE_HTML, base_url="https://example.com/news/night-bus-pilot")

    print("== Metadata ==")
    print(json.dumps(
        {k: report["metadata"][k] for k in ("title", "description", "canonical")},
        indent=2,
    ))

    print("\n== Headings ==")
    for heading in report["structure"]["headings"]:
        print(f"h{heading['level']}: {heading['text']}")

    print("\n== Main text ==")
    print(report["main_text"])

    print("\n== Tables ==")
    print(json.dumps(report["tables"][0]["records"], indent=2))

    print("\n== Links ==")
    for link in report["links"]:
        print(f"- {link['text']!r} -> {link['resolved_url']} ({link['kind']})")

    print("\n== Sanitized fragment ==")
    dirty = '<p onclick="evil()">Hello <a href="javascript:alert(1)">world</a></p><script>x()</script>'
    print(call_tool("sanitize_html", {"html": dirty}))

    print("\n== Available tools ==")
    for tool in list_tools():
        print(f"- {tool['name']}: {tool['description']}")


if __name__ == "__main__":
    main()
