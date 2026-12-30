# Coverage audit: 東京都 市場統計情報 (newest 12 months), 大田市場, 国内, 果実 vs what the site shows.
import json, csv, collections
WIN = json.load(open("src/tokyo_window.json", encoding="utf-8"))["label"]
D = json.load(open("data.json", encoding="utf-8")); O = json.load(open("ota.json", encoding="utf-8"))
rows = [r for r in csv.DictReader(open("src/tokyo_fruit.csv", encoding="utf-8")) if r["market"] == "大田市場" and r["dom"] == "国内"]
vol = collections.defaultdict(lambda: [0.0] * 12)
for r in rows: vol[(r["chu"], r["item"], r["pref"])][int(r["ym"]) % 100 - 1] += float(r["kg"] or 0) / 1000
T = sum(sum(v) for v in vol.values())
item_tot = collections.Counter(); 
for (c, it, p), v in vol.items(): item_tot[(c, it)] += sum(v)
# which (item, pref) pairs have a row; which months of it are shown
shown = collections.defaultdict(lambda: [False] * 12)   # (item, pref) -> month shown in some row
FJ = [f["j"] for f in D["fruits"]]
for r in D["rows"]:
    if r["k"] or r.get("m"): continue
    for it in O["gi"][f"{FJ[r['f']]}|{r['g']}"]:
        for m in range(12):
            if r["s"][m * 3:m * 3 + 3] != "...": shown[(it, r["r"])][m] = True
mapped = {it for items in O["gi"].values() for it in items}
print(f"大田市場 国產果實 {WIN} 合計 {T:,.0f} t；品目 {len(item_tot)} 個")
# 1) items with no group at all
un = [(c, it, t) for (c, it), t in item_tot.items() if it not in mapped]
print("\n[1] 完全冇對應組嘅品目：", f"{sum(t for *_, t in un):,.0f} t ({sum(t for *_, t in un)/T*100:.2f}%)")
for c, it, t in sorted(un, key=lambda x: -x[2]):
    top = sorted(((p, sum(v)) for (c2, i2, p), v in vol.items() if i2 == it), key=lambda x: -x[1])[:4]
    print(f"   {c}/{it}: {t:,.1f} t", [(p, round(x, 1)) for p, x in top])
# 2) mapped item, origin has no row
miss = [(it, p, sum(v)) for (c, it, p), v in vol.items() if it in mapped and (it, p) not in shown]
print("\n[2] 品目有組、但該產地冇行：", f"{sum(x[2] for x in miss):,.0f} t ({sum(x[2] for x in miss)/T*100:.2f}%)，{len(miss)} 對")
for it, p, t in sorted(miss, key=lambda x: -x[2])[:25]: print(f"   {it}/{p}: {t:.1f} t ({t/item_tot[[k for k in item_tot if k[1]==it][0]]*100:.1f}% of item)")
# 3) row exists, month not shown
hid = [(it, p, m + 1, v[m]) for (c, it, p), v in vol.items() if (it, p) in shown for m in range(12) if v[m] > 0 and not shown[(it, p)][m]]
print("\n[3] 有行、但該月冇顯示：", f"{sum(x[3] for x in hid):,.0f} t ({sum(x[3] for x in hid)/T*100:.2f}%)，{len(hid)} 格")
for it, p, m, t in sorted(hid, key=lambda x: -x[3])[:15]: print(f"   {it}/{p} {m}月: {t:.1f} t")
cov = sum(v[m] for (c, it, p), v in vol.items() for m in range(12) if shown.get((it, p), [False] * 12)[m])
print(f"\n數量覆蓋率（有行兼該月有顯示）：{cov/T*100:.2f}%")
# 4) prefectures
pt = collections.Counter(); pc = collections.Counter()
for (c, it, p), v in vol.items():
    pt[p] += sum(v); pc[p] += sum(v[m] for m in range(12) if shown.get((it, p), [False] * 12)[m])
site_p = {r["r"] for r in D["rows"] if r["r"]}
print("\n[4] 完全冇行嘅都道府縣：", [(p, round(pt[p], 1)) for p in D["pref"] if p not in site_p])
print("    覆蓋率最低嘅產地：", [(p, round(pt[p]), f"{pc[p]/pt[p]*100:.0f}%") for p in sorted(pt, key=lambda p: pc[p] / pt[p]) if pt[p] >= 20][:12])
# per prefecture: biggest item not shown
print("    每個產地最大嘅未顯示品目（≥10 t）：")
best = {}
for it, p, t in miss + [(c + "/" + it if False else it, p, sum(v)) for (c, it, p), v in vol.items() if it not in mapped]:
    if t >= 10 and t > best.get(p, ("", 0))[1]: best[p] = (it, t)
print("   ", [(p, it, round(t, 1)) for p, (it, t) in sorted(best.items(), key=lambda x: -x[1][1])])
# 5) rows shown without volume in a shown month (should be none)
bad = []
for r in D["rows"]:
    if r["k"] or r.get("m"): continue
    v = O["rows"][f"{FJ[r['f']]}|{r['g']}|{r['r']}"]["v"]
    bad += [(FJ[r["f"]], r["g"], r["r"], m + 1) for m in range(12) if r["s"][m * 3:m * 3 + 3] != "..." and v[m] <= 0]
print("\n[5] 有顯示但該期間冇數量嘅月份：", len(bad), bad[:5])
print("[6] 冇大田數據支持嘅行：不分產地品種", sum(1 for r in D["rows"] if r["k"] == 1 and not r.get("m")), "行；其他市場斜紋", sum(1 for r in D["rows"] if r.get("m")), "行")
