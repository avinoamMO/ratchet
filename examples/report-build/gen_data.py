import json, random, sys
def make(n, cats, seed):
    r = random.Random(seed)
    recs = [{"id": f"SKU-{seed}{i:04d}", "name": f"Item {i}", "category": r.choice(cats),
             "price": round(r.uniform(5, 500), 2)} for i in range(n)]
    recs += r.sample(recs, max(1, n // 10))  # duplicates the build must remove
    r.shuffle(recs)
    return recs
json.dump(make(60, ["audio", "video", "cables", "storage"], 1), open("data/catalog.json", "w"), indent=1)
json.dump(make(10, ["audio", "video"], 2), open("data/holdout-small.json", "w"), indent=1)
json.dump(make(120, ["audio", "video", "cables", "storage", "power", "mounts", "lighting"], 3), open("data/holdout-wide.json", "w"), indent=1)
