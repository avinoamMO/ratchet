"""Quality gate: compare a candidate report with the reference. Exit 1 on any regression."""
import re, sys

def parse(path):
    text = open(path).read()
    lines = text.splitlines()
    rows = {m[1]: (m[2], m[3]) for m in (re.match(r"\| (SKU-\S+) \| .*? \| ([\d.]+) \| ([\d.]+) \|$", l) for l in lines) if m}
    return {
        "items": next((l for l in lines if l.startswith("Items:")), None),
        "rows": rows,
        "sections": [l for l in lines if l.startswith("## ")],
        "averages": [l for l in lines if l.startswith("Average rating:")],
        "ends": bool(lines) and lines[-1] == "End of report",
        "placeholders": [l for l in lines if re.search(r"\b(Loading|undefined|TODO|null|nan|None)\b", l, re.I)],
        "empty_sections": sum(1 for i, l in enumerate(lines) if l.startswith("## ") and not any(x.startswith("| SKU-") for x in lines[i+1:i+6])),
    }

ref, cand = parse(sys.argv[1]), parse(sys.argv[2])
checks = [
    ("1 item count equals baseline", ref["items"] == cand["items"]),
    ("2 SKU set equals baseline", set(ref["rows"]) == set(cand["rows"])),
    ("3 price and rating per SKU equal baseline", ref["rows"] == cand["rows"]),
    ("4 sections and averages equal baseline", ref["sections"] == cand["sections"] and ref["averages"] == cand["averages"]),
    ("5 no placeholder text or empty sections", not cand["placeholders"] and cand["empty_sections"] == 0),
    ("6 ends with 'End of report'", cand["ends"]),
]
for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
if not ref["rows"] == cand["rows"]:
    diff = [k for k in ref["rows"] if ref["rows"].get(k) != cand["rows"].get(k)]
    print(f"  {len(diff)} of {len(ref['rows'])} SKUs differ, e.g. {diff[:3]}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
