"""Writes reports/golden_report.html: JS results next to Python results.

Run:  pytest tests/test_report.py -s
The summary counts every golden case. The detail tables show a sample (the 1st
and 15th of each month) plus every case that is not exactly equal.
"""

import html
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from test_golden import FIELDS, GROUPS, compare

REPORT = Path(__file__).resolve().parent.parent / "reports" / "golden_report.html"
STATUSES = ("equal", "1s", "skipped", "mismatch")


def _fmt(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, float) and v != v:
        return "NaN"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return html.escape(json.dumps(v) if isinstance(v, bool) else str(v))


def _cell(js, py, status) -> str:
    return (f'<td class="{status}"><span class="js">{_fmt(js)}</span>'
            f'<span class="py">{_fmt(py)}</span></td>')


def _sampled(case, rows) -> bool:
    return case["when"][8:10] in ("01", "15") or "hostUtc" in case or any(r[3] not in ("equal", "info") for r in rows)


def build_report():
    totals, group_rows, sections = Counter(), [], []
    for group in sorted(GROUPS):
        counts, body, columns = Counter(), [], None
        for case in GROUPS[group]:
            rows = compare(case)
            counts.update(r[3] for r in rows if r[3] != "info")
            if columns is None:
                columns = [r[0] for r in rows]
            if _sampled(case, rows):
                note = ' <abbr title="JS result from a UTC host (DST change day)">UTC</abbr>' if "hostUtc" in case else ""
                cells = "".join(_cell(js, py, st) for _, js, py, st in rows)
                flag = "diff" if any(r[3] in ("1s", "skipped", "mismatch") for r in rows) else ""
                body.append(f'<tr class="{flag}"><th>{case["when"].replace("T", " ")[:16]}{note}</th>{cells}</tr>')
        totals.update(counts)
        gid = group.replace(":", "-").replace(".", "-")
        status = "mismatch" if counts["mismatch"] else "equal"
        group_rows.append(
            f'<tr><th><a href="#{gid}">{html.escape(group)}</a></th><td>{len(GROUPS[group])}</td>'
            + "".join(f"<td>{counts[s]}</td>" for s in STATUSES)
            + f'<td class="{status}">{"FAIL" if counts["mismatch"] else "PASS"}</td></tr>'
        )
        head = "".join(f"<th>{html.escape(c)}</th>" for c in columns)
        sections.append(
            f'<details id="{gid}" data-group="{html.escape(group)}"><summary>{html.escape(group)} '
            f'<span class="badge {status}">{counts["mismatch"]} mismatches</span> '
            f'<span class="muted">{len(body)} of {len(GROUPS[group])} cases shown</span></summary>'
            f'<div class="scroll"><table class="cases"><thead><tr><th>when</th>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div></details>'
        )

    cards = "".join(
        f'<div class="card {s}"><b>{totals[s]:,}</b><span>{label}</span></div>'
        for s, label in (("equal", "equal"), ("1s", "within 1 s"), ("skipped", "skipped"), ("mismatch", "mismatches"))
    )
    total_cases = sum(len(c) for c in GROUPS.values())
    page = TEMPLATE.format(
        generated=datetime.now().strftime("%Y-%m-%d %H:%M"),
        cases=f"{total_cases:,}",
        values=f"{sum(totals.values()):,}",
        cards=cards,
        group_rows="".join(group_rows),
        sections="".join(sections),
        fields=len(FIELDS),
    )
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(page, encoding="utf-8")
    return totals


def test_html_report():
    totals = build_report()
    print(f"\nreport: {REPORT.as_uri()}")
    assert totals["mismatch"] == 0


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>jewish-zmanim: JS vs Python</title>
<style>
  :root {{ --ok:#1a7f37; --ok-bg:#e6f4ea; --warn:#9a6700; --warn-bg:#fff4d6; --bad:#cf222e; --bad-bg:#ffe5e5;
          --skip:#57606a; --skip-bg:#eef0f2; --line:#d0d7de; --muted:#57606a; }}
  * {{ box-sizing:border-box; }}
  body {{ font:14px/1.4 system-ui, sans-serif; margin:0; padding:16px; color:#1f2328; }}
  h1 {{ font-size:1.4rem; margin:0 0 4px; }}
  .muted {{ color:var(--muted); font-weight:normal; }}
  .cards {{ display:flex; flex-wrap:wrap; gap:8px; margin:16px 0; }}
  .card {{ flex:1 1 140px; padding:10px 12px; border-radius:8px; border:1px solid var(--line); }}
  .card b {{ display:block; font-size:1.4rem; }}
  .equal {{ background:var(--ok-bg); }}  .equal b, td.equal {{ color:var(--ok); }}
  .\\31 s {{ background:var(--warn-bg); }}
  .skipped {{ background:var(--skip-bg); }}
  .mismatch {{ background:var(--bad-bg); }}  .card.mismatch b {{ color:var(--bad); }}
  .scroll {{ overflow-x:auto; border:1px solid var(--line); border-radius:6px; }}
  table {{ border-collapse:collapse; width:100%; }}
  th, td {{ padding:4px 8px; border-bottom:1px solid var(--line); text-align:left; white-space:nowrap; }}
  thead th {{ position:sticky; top:0; background:#f6f8fa; font-size:12px; }}
  table.cases tbody th {{ position:sticky; left:0; background:#fff; font-weight:600; }}
  td span {{ display:block; font-variant-numeric:tabular-nums; }}
  td span.js {{ color:#0550ae; }}  td span.js::before {{ content:"JS "; font-size:10px; color:var(--muted); }}
  td span.py::before {{ content:"PY "; font-size:10px; color:var(--muted); }}
  td.equal span.js {{ display:none; }}  td.equal span.py::before {{ content:""; }}
  body.both td.equal span.js {{ display:block; }}  body.both td.equal span.py::before {{ content:"PY "; }}
  td.info span.js {{ color:var(--muted); }}
  .controls {{ display:flex; flex-wrap:wrap; gap:12px; align-items:center; margin:16px 0 8px; }}
  .controls input[type=search] {{ padding:6px 8px; min-width:220px; flex:1 1 220px; max-width:360px; }}
  details {{ margin:8px 0; }}
  summary {{ cursor:pointer; padding:6px 0; font-weight:600; }}
  .badge {{ font-size:12px; padding:1px 8px; border-radius:10px; }}
  .badge.equal {{ color:var(--ok); }}  .badge.mismatch {{ color:var(--bad); }}
  body.only-diff table.cases tbody tr:not(.diff) {{ display:none; }}
  .legend span {{ padding:1px 6px; border-radius:4px; margin-right:4px; }}
</style>
</head>
<body>
<h1>jewish-zmanim: JS vs Python</h1>
<div class="muted">Generated {generated} from golden/golden.json.gz &middot; {cases} cases &middot; {fields} fields per case &middot; {values} compared values</div>

<div class="cards">{cards}</div>

<p class="legend"><span class="equal">equal</span><span class="1s">within 1 s</span>
<span class="skipped">skipped: epoch on a DST change day (JS uses host time)</span><span class="mismatch">mismatch</span>
&middot; <abbr title="JS result from a UTC host">UTC</abbr> = the JS host-timezone bug on a DST change day, compared with the JS result from a UTC host.</p>

<h2>Groups</h2>
<div class="scroll"><table>
<thead><tr><th>group</th><th>cases</th><th>equal</th><th>within 1 s</th><th>skipped</th><th>mismatch</th><th>result</th></tr></thead>
<tbody>{group_rows}</tbody>
</table></div>

<h2>Details</h2>
<p class="muted">Each table shows the 1st and 15th of each month, every DST change day, and every case that is not exactly equal.
An equal cell shows the value once. A different cell shows the JS value (blue) above the Python value.</p>
<div class="controls">
  <input type="search" id="filter" placeholder="Filter groups (e.g. israel, melbourne)" aria-label="Filter groups">
  <label><input type="checkbox" id="both"> Show JS and PY in every cell</label>
  <label><input type="checkbox" id="onlyDiff"> Only rows that are not exactly equal</label>
  <button type="button" id="expand">Open all</button>
</div>
{sections}

<script>
  const $ = (id) => document.getElementById(id);
  $('both').onchange = (e) => document.body.classList.toggle('both', e.target.checked);
  $('onlyDiff').onchange = (e) => document.body.classList.toggle('only-diff', e.target.checked);
  $('filter').oninput = (e) => {{
    const q = e.target.value.toLowerCase();
    document.querySelectorAll('details[data-group]').forEach((d) => {{ d.hidden = !d.dataset.group.toLowerCase().includes(q); }});
  }};
  $('expand').onclick = (e) => {{
    const open = e.target.textContent === 'Open all';
    document.querySelectorAll('details[data-group]:not([hidden])').forEach((d) => {{ d.open = open; }});
    e.target.textContent = open ? 'Close all' : 'Open all';
  }};
</script>
</body>
</html>
"""
