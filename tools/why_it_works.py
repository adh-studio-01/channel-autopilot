"""Why do some reels work?  Compares every Instagram reel in data/posts.csv.   python tools/why_it_works.py
Only the standard library is needed. With this few posts the correlations are hints, not proof."""
import csv, datetime as dt, pathlib, random, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Lengths in seconds: Instagram doesn't report them, so add new reels here (part of the title: seconds).
LENGTH = {"BITS Hyderabad": 58, "BITS Pilani": 59, "BITS Goa": 58, "IIT Delhi": 29, "Karna": 43, "Arjun": 44, "No walls": 28,
          "Pompeii": 24.5, "ASU": 43, "Harvard": 45, "NYU": 39, "UCLA": 57, "USC": 58}


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2
        i = j + 1
    return out


def spearman(x, y):
    a, b = ranks(x), ranks(y)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    top = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    bottom = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5
    return top / bottom if bottom else 0.0


def p_value(x, y, runs=20000):
    real, rng, y, hits = abs(spearman(x, y)), random.Random(1), list(y), 0
    for _ in range(runs):
        rng.shuffle(y)
        hits += abs(spearman(x, y)) >= real - 1e-12
    return (hits + 1) / (runs + 1)


rows = []
for r in csv.DictReader((ROOT / "data" / "posts.csv").open(encoding="utf-8")):
    if r["platform"] != "instagram" or not r["skip_rate"]:
        continue
    fix = lambda t: dt.datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", t))
    length = next((s for k, s in LENGTH.items() if k in r["title"]), None)
    rows.append({"title": r["title"][:44], "channel": r["channel"], "hours": (fix(r["checked"]) - fix(r["posted"])).total_seconds() / 3600, "views": int(r["views"]), "reach": int(r["reach"]),
                 "share": 100 * int(r["shares"]) / int(r["reach"]), "like": 100 * int(r["likes"]) / int(r["reach"]), "save": 100 * int(r["saves"]) / int(r["reach"]),
                 "skip": float(r["skip_rate"]), "watch": float(r["avg_watch_s"]), "part": 100 * float(r["avg_watch_s"]) / length if length else None})
rows.sort(key=lambda r: -r["views"])
print(f"{'reel':45}{'views':>7}{'hrs':>5}{'shares/100':>11}{'skip%':>7}{'watch s':>8}{'watched%':>9}{'likes/100':>10}{'saves/100':>10}")
for r in rows:
    print(f"{r['title']:45}{r['views']:7}{r['hours']:5.0f}{r['share']:11.1f}{r['skip']:7.0f}{r['watch']:8.1f}{r['part'] or 0:9.0f}{r['like']:10.1f}{r['save']:10.2f}")
for name, group in (("all reels", rows), ("reels over 12 hours old", [r for r in rows if r["hours"] > 12])):
    print(f"\nRank correlation with reach, {name} (n={len(group)})")
    for key, label in (("share", "shares per 100 reached"), ("skip", "skipped early"), ("watch", "seconds watched"), ("part", "% of the video watched"), ("like", "likes per 100 reached"), ("hours", "hours live")):
        g = [r for r in group if r[key] is not None]
        x, y = [r[key] for r in g], [r["reach"] for r in g]
        print(f"  {label:26}{spearman(x, y):+.2f}   p={p_value(x, y):.3f}")
