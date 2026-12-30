# Merge 東京都中央卸売市場「市場統計情報」(大田市場, 国内, monthly kg by item x origin; the newest 12 months,
# one of each calendar month, see fetch_tokyo.py). "2025" in the comments below means that 12-month window.
# into the Tokyo Seika calendar in data.json. Run right after build_data.py.
#
# Rule (month level): a month's status from 2025 volumes is
#   D (當造)   = volume >= 30% of the row's own peak month
#   L (有出貨) = volume >= 2% of the peak month, or >= 5 t
# The 30% / 2% cut-offs were chosen so that, over the 342 rows both sources share, the number of
# dark months and of shipping months stays about the same as in the old calendar.
# Where the old calendar's month agrees with 2025, its 旬 cells are kept; where it disagrees, 2025 wins:
# the month takes the 2025 status (old 旬 edges inside that month are kept when the old month had some shipping).
# Origins: an origin the old calendar lists is dropped when 2025 is below 1% of the group and below 10 t;
# an origin it does not list is added at >= 2% of the group or >= 20 t (and at least 1 t).
import json, csv, collections

TD, TL, FLOOR = 0.30, 0.02, 5000.0
KEEP = (0.01, 10000.0)   # old origin stays if share >= 1% or >= 10 t
ADD = (0.02, 20000.0)    # new origin enters if share >= 2% or >= 20 t

D = json.load(open("data.json", encoding="utf-8"))
assert not any(r.get("m") for r in D["rows"]) and "キウイフルーツ" not in [f["j"] for f in D["fruits"]], "run build_data.py first"
PREF = D["pref"]

vol = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0] * 12))  # item -> pref -> 12 kg
for r in csv.DictReader(open("src/tokyo_fruit.csv", encoding="utf-8")):
    if r["market"] == "大田市場" and r["dom"] == "国内" and r["pref"] in PREF:
        vol[r["item"]][r["pref"]][int(r["ym"]) % 100 - 1] += float(r["kg"] or 0)

# calendar group -> 2025 items
MAP = {"ぽんかん": ["ポンカン"], "あまなつ": ["あまなつかん"], "紅まどんな（愛媛果試第28号）": ["愛媛果試第28号"],
       "刀根早生": ["刀根"], "ほし柿": ["ほしがき"], "デラウェア": ["デラウエア"], "アールス": ["アールスメロン"],
       "貴味": ["貴味メロン"], "クインシー": ["クインシーメロン"], "小玉すいか": ["こだますいか"], "いちじく": ["いちぢく"]}
FULL = {"もも類": ["白鳳", "あかつき", "川中島白桃", "なつっこ", "その他のもも"], "すもも類": ["すもも"],
        "いちご類": ["その他いちご", "とちおとめ", "あまおう", "紅ほっぺ", "いちごさん", "とちあいか"], "おうとう": ["おうとう"],
        "西洋なし類": ["ラ・フランス", "その他の西洋なし"]}
def items_of(fj, g):
    if g == "全品種": return FULL[fj]
    it = MAP.get(g, [g])
    assert all(x in vol for x in it), (fj, g)
    return it

def agg(items):
    a = collections.defaultdict(lambda: [0.0] * 12)
    for it in items:
        for p, v in vol[it].items():
            for i in range(12): a[p][i] += v[i]
    return a

def status(v):
    pk = max(v)
    return ["D" if x > 0 and x >= TD * pk else ("L" if x > 0 and (x >= TL * pk or x >= FLOOR) else ".") for x in v]

def merge(old, v):
    st = status(v); out = ""; changed = 0
    for m in range(12):
        seg = old[m * 3:m * 3 + 3]; X = st[m]
        oc = "D" if "D" in seg else ("L" if "L" in seg else ".")
        if oc == X: out += seg; continue
        changed += 1
        if X == ".": out += "..."
        elif oc == ".": out += X * 3
        else: out += "".join(X if c != "." else "." for c in seg)
    return out, changed

FI = {f["j"]: i for i, f in enumerate(D["fruits"])}
# 西洋なし: the calendar's single group becomes 全品種 so that ラ・フランス can sit beside it
for r in D["rows"]:
    if r["g"] == "西洋なし類": r["g"] = r["v"] = "全品種"

OTA = {}      # "fruit|group|pref" -> {"v": [12 t], "sh": share %, "it": item label}
stat = collections.Counter(); log = {"drop": [], "add": []}
def record(fj, g, p, v, T, items):
    OTA[f"{fj}|{g}|{p}"] = {"v": [round(x / 1000, 2) for x in v], "sh": round(100 * sum(v) / T, 1) if T else 0, "it": "+".join(items)}

GI = {}      # (fruit, group) -> 2025 items
def build_group(fj, g, items, oldrows):
    """returns the rows of one origin-level group, in prefecture-code order"""
    GI[(fj, g)] = items
    a = agg(items); T = sum(sum(v) for v in a.values()); out = []
    old = {r["r"]: r for r in oldrows}
    for p in sorted(set(a) | set(old), key=PREF.index):
        v = a.get(p, [0.0] * 12); tot = sum(v); sh = tot / T if T else 0
        if p in old:
            if not (sh >= KEEP[0] or tot >= KEEP[1]):
                log["drop"].append(f"{fj}/{g}/{p} {tot/1000:.1f}t"); stat["dropped"] += 1; continue
            s, ch = merge(old[p]["s"], v)
            stat["months_total"] += 12; stat["months_changed"] += ch; stat["rows_kept"] += 1; stat["rows_touched"] += ch > 0
            r = dict(old[p]); r["s"] = s
        else:
            if not (sh >= ADD[0] or tot >= ADD[1]) or tot < 1000: continue   # and never a row under 1 t a year
            s = "".join(c * 3 for c in status(v))
            log["add"].append(f"{fj}/{g}/{p} {tot/1000:.0f}t"); stat["added"] += 1
            r = {"f": FI[fj], "g": g, "v": g, "r": p, "s": s, "n": "", "k": 0}
        if set(r["s"]) == {"."}: continue
        record(fj, g, p, v, T, items); out.append(r)
    return out

# 1) existing origin-level groups
groups = collections.OrderedDict()
for r in D["rows"]:
    if r["k"] == 0: groups.setdefault((r["f"], r["g"]), []).append(r)
newgroup = {}
for (f, g), rs in groups.items():
    fj = D["fruits"][f]["j"]
    newgroup[(f, g)] = build_group(fj, g, items_of(fj, g), rs)

# 2) groups the 2025 statistics split out but the calendar only had as a variety line (or not at all)
NEW = [("いちご類", "とちあいか", ["とちあいか"]), ("いちご類", "いちごさん", ["いちごさん"]),
       ("もも類", "白鳳", ["白鳳"]), ("もも類", "あかつき", ["あかつき"]), ("もも類", "川中島白桃", ["川中島白桃"]),
       ("もも類", "なつっこ", ["なつっこ"]), ("もも類", "ネクタリン", ["ネクタリン"]),
       ("西洋なし類", "ラ・フランス", ["ラ・フランス"]),
       ("その他メロン類", "オトメ", ["オトメメロン"]), ("その他メロン類", "レノン", ["レノンメロン"]),
       ("その他メロン類", "プリンス", ["プリンス"]), ("その他メロン類", "アムス", ["アムスメロン"])]
# the statistics' own "その他" items, by origin: without them an origin that only ships unlisted cultivars
# (北海道 melons are all recorded under その他メロン) would not appear at all
REST = "其他（未分品種）"
NEW += [("その他メロン類", REST, ["その他メロン"]), ("その他かんきつ類", REST, ["その他かんきつ類"]),
        ("その他りんご類", REST, ["その他りんご"]), ("その他日本なし類", REST, ["その他の日本なし"]),
        ("かき類", REST, ["その他かき"]), ("その他ぶどう類", REST, ["その他ぶどう"])]
# 3) fruits the calendar does not cover
for fj, fz, cat, item in (("キウイフルーツ", "奇異果", "奇異果", "キウイ"), ("ネーブルオレンジ", "臍橙", "柑橘類", "ネーブル"),
                         ("パインアップル", "菠蘿", "菠蘿", "パイン"),
                         ("ゆず", "柚子", "柑橘類", "ゆず"),                      # 統計歸入野菜（その他野菜類）
                         ("グレープフルーツ", "西柚", "柑橘類", "グレープ"),
                         ("バレンシアオレンジ", "バレンシア橙", "柑橘類", "バレンシア"),
                         ("パパイヤ", "木瓜", "木瓜", "パパイヤ"),
                         ("バナナ", "香蕉", "香蕉", "バナナ")):
    if cat not in D["cats"]: D["cats"].append(cat)
    D["fruits"].append({"j": fj, "z": fz, "c": D["cats"].index(cat), "u": ""}); FI[fj] = len(D["fruits"]) - 1
    FULL[fj] = [item]; NEW.append((fj, "全品種", [item]))
extra = collections.defaultdict(list)
for fj, g, items in NEW:
    rows = build_group(fj, g, items, [])
    assert rows, (fj, g)
    extra[FI[fj]].append(rows); stat["new_groups"] += 1
replaced = {(fj, g) for fj, g, _ in NEW}

# reassemble: per fruit -> origin groups (old order), new groups, then variety-only rows minus the ones now split by origin
out = []
for fi, f in enumerate(D["fruits"]):
    seen = []
    for r in D["rows"]:
        if r["f"] == fi and r["k"] == 0 and (fi, r["g"]) not in seen: seen.append((fi, r["g"]))
    for key in seen: out += newgroup[key]
    for rows in extra.get(fi, []): out += rows
    for r in D["rows"]:
        if r["f"] == fi and r["k"] == 1:
            if (f["j"], r["v"]) in replaced: stat["variety_lines_replaced"] += 1; continue
            out.append(r)
D["rows"] = out
open("data.json", "w", encoding="utf-8").write(json.dumps(D, ensure_ascii=False, separators=(",", ":")))

# per-fruit item totals (all domestic origins) for the 全類數字 panel
OTAF = {}
for fj in FI:
    names = []
    for r in D["rows"]:
        if D["fruits"][r["f"]]["j"] == fj and r["k"] == 0:
            for it in GI[(fj, r["g"])]:
                if it not in names: names.append(it)
    OTAF[fj] = [[it, [round(sum(v[i] for v in vol[it].values()) / 1000, 1) for i in range(12)]] for it in names]
json.dump({"rows": OTA, "fruit": OTAF, "gi": {f"{a}|{b}": v for (a, b), v in GI.items()}, "stat": dict(stat), "log": log}, open("ota.json", "w", encoding="utf-8"), ensure_ascii=False)
print(dict(stat))
print("dropped:", log["drop"]); print("added:", log["add"])
