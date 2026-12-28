"""Build a catalog report: load -> dedupe -> enrich (slow rating lookup) -> render."""
import hashlib, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone


def lookup_rating(sku):
    """Stand-in for a slow external lookup. Deterministic per SKU."""
    time.sleep(0.04)
    return int(hashlib.sha256(sku.encode()).hexdigest(), 16) % 41 / 10 + 1.0


def load(path):
    with open(path) as f:
        return json.load(f)


def dedupe(records):
    seen, out = set(), []
    for r in records:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out


def enrich(records):
    # Lookups are I/O-bound and independent; Executor.map returns results in input order.
    with ThreadPoolExecutor(max_workers=16) as pool:
        ratings = pool.map(lookup_rating, [r["id"] for r in records])
        for r, rating in zip(records, ratings):
            r["rating"] = rating
    return records


def render(records, out_path):
    time.sleep(0.3)  # template engine warm-up
    cats = sorted({r["category"] for r in records})
    lines = ["# Catalog report", f"Generated: {datetime.now(timezone.utc).isoformat()}", "",
             f"Items: {len(records)}", ""]
    for c in cats:
        rows = sorted((r for r in records if r["category"] == c), key=lambda r: r["id"])
        lines += [f"## {c}", "", "| id | name | price | rating |", "|---|---|---|---|"]
        lines += [f"| {r['id']} | {r['name']} | {r['price']:.2f} | {r['rating']:.1f} |" for r in rows]
        avg = sum(r["rating"] for r in rows) / len(rows)
        lines += ["", f"Average rating: {avg:.2f}", ""]
    lines.append("End of report")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "data/catalog.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "dist/report.md"
    t = [time.perf_counter()]
    records = dedupe(load(src)); t.append(time.perf_counter())
    records = enrich(records); t.append(time.perf_counter())
    render(records, out); t.append(time.perf_counter())
    if "--timings" in sys.argv:
        print(f"load+dedupe {t[1]-t[0]:.2f}s  enrich {t[2]-t[1]:.2f}s  render {t[3]-t[2]:.2f}s", file=sys.stderr)


if __name__ == "__main__":
    main()
