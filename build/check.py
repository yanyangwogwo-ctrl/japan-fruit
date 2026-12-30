#!/usr/bin/env python3
"""Last step of the build: refuse to publish a build that looks wrong, say what changed, then publish.

Reads the fresh build in this folder (index.html, cmp.json, audit.log) and the published copies at the repo root.
Writes last_update.json and copies index.html and cmp.json to the repo root. Exits 1 without publishing when a check fails.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MIN_COVERAGE = 97.0      # % of 大田市場 domestic fruit volume the site shows (audit.py)
MAX_UNMAPPED = 1.0       # % of volume in items no group of the site covers
MAX_ROWS_GONE = 0.15     # share of published rows that may disappear in one update


def rows_of(path):
    s = open(path, encoding="utf-8").read()
    d = json.loads(re.search(r'<script type="application/json" id="d">(.*?)</script>', s, re.S).group(1))
    fj = [f["j"] for f in d["fruits"]]
    return {f"{fj[r['f']]}|{r['g']}|{r['v']}|{r['r']}|{r.get('m', '')}": r["s"] for r in d["rows"]}


audit = open(os.path.join(HERE, "audit.log"), encoding="utf-8").read()
cov = float(re.search(r"數量覆蓋率.*?：([\d.]+)%", audit).group(1))
unm = float(re.search(r"\[1\] 完全冇對應組嘅品目：.*?\(([\d.]+)%\)", audit).group(1))
sec1 = audit.split("[1]")[1].split("[2]")[0]
unmapped = [[n, float(t.replace(",", ""))] for n, t in re.findall(r"^\s+(\S+/\S+): ([\d.,]+) t", sec1, re.M)]
no_volume = int(re.search(r"\[5\].*?：\s*(\d+)", audit).group(1))

new = rows_of(os.path.join(HERE, "index.html"))
old = rows_of(os.path.join(ROOT, "index.html")) if os.path.exists(os.path.join(ROOT, "index.html")) else {}
added = sorted(k for k in new if k not in old)
gone = sorted(k for k in old if k not in new)
both = [k for k in new if k in old]
rows_changed = [k for k in both if new[k] != old[k]]
months_changed = sum(1 for k in both for m in range(12) if new[k][m * 3:m * 3 + 3] != old[k][m * 3:m * 3 + 3])
win = json.load(open(os.path.join(HERE, "src", "tokyo_window.json"), encoding="utf-8"))

problems = []
if cov < MIN_COVERAGE: problems.append(f"coverage {cov}% is below {MIN_COVERAGE}%")
if unm > MAX_UNMAPPED: problems.append(f"{unm}% of volume is in items the site has no group for")
if no_volume: problems.append(f"{no_volume} shown months have no volume behind them")
if old and len(gone) > MAX_ROWS_GONE * len(old): problems.append(f"{len(gone)} of {len(old)} published rows would disappear")

summary = {"period": win["label"], "months": win["months"], "fetched": win.get("fetched"),
           "coverage_pct": cov, "unmapped_pct": unm, "unmapped_items": unmapped,
           "rows": len(new), "rows_before": len(old), "rows_added": added, "rows_removed": gone,
           "rows_with_changed_months": len(rows_changed), "month_cells_changed": months_changed,
           "problems": problems}
print(f"period {win['label']} | coverage {cov}% | rows {len(old)} -> {len(new)} (+{len(added)} -{len(gone)}) | "
      f"{len(rows_changed)} rows / {months_changed} months changed")
if problems:
    print("NOT PUBLISHED:", "; ".join(problems))
    sys.exit(1)
same = all(os.path.exists(os.path.join(ROOT, f)) and
           open(os.path.join(HERE, f), "rb").read() == open(os.path.join(ROOT, f), "rb").read() for f in ("index.html", "cmp.json"))
if same:
    print("identical to what is published; nothing to do")   # last_update.json keeps describing the last real update
    sys.exit(0)
json.dump(summary, open(os.path.join(HERE, "last_update.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for f in ("index.html", "cmp.json"):
    shutil.copyfile(os.path.join(HERE, f), os.path.join(ROOT, f))
print("published to the repo root")
