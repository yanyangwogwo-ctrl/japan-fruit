import json, re
S = "src/"

def nums(s, n):
    a = [None if x == "" else float(x) for x in s.split(",")]
    assert len(a) == n, (s, n, len(a))
    return a

# ---------- parse sources ----------
def parse_blocks(path):
    blocks, cur = {}, None
    for line in open(S + path, encoding="utf-8").read().strip().split("\n"):
        if line.startswith("#"):
            cur = line[1:].split("|")[0]
            blocks[cur] = []
        else:
            k, v = line.split("|", 1)
            blocks[cur].append((k, v))
    return blocks

maff = {}
for name, lines in parse_blocks("maff2025.txt").items():
    o = {"t": None, "p": None, "r": {}}
    for k, v in lines:
        if k == "T": o["t"] = nums(v, 36)
        elif k == "P": o["p"] = nums(v, 36)
        else: o["r"][k] = nums(v, 36)
    maff[name] = o

ngy = {}
for name, lines in parse_blocks("nagoya2025.txt").items():
    o = {"t": None, "p": None, "r": {}}
    for k, v in lines:
        if k == "T": o["t"] = nums(v, 12)
        elif k == "P": o["p"] = [None if (x is None or x <= 0 or x > 30000) else x for x in nums(v, 12)]
        else: o["r"][k] = nums(v, 12)
    ngy[name] = o

fk = {}
for name, lines in parse_blocks("fukuoka2025.txt").items():
    o = {"q": None, "p": None, "a": {}, "s": None}
    for k, v in lines:
        if k == "Q": o["q"] = nums(v, 12)
        elif k == "P": o["p"] = nums(v, 12)
        elif k == "A": o["a"] = {x.split(":")[0]: float(x.split(":")[1]) for x in v.split(",")}
        elif k == "S": o["s"] = float(v)
    fk[name] = o

tk = {}
for name, lines in parse_blocks("tokushima2025.txt").items():
    o = {"t": None, "r": {}}
    for k, v in lines:
        if k == "T": o["t"] = nums(v, 12)
        else: o["r"][k] = nums(v, 12)
    tk[name] = o

osk = {}   # 大阪府中央卸売市場 2025 (extract_osaka25.py): item -> domestic total and per-prefecture monthly tonnes
for name, lines in parse_blocks("osaka2025.txt").items():
    o = {"t": None, "r": {}}
    for k, v in lines:
        if k == "T": o["t"] = nums(v, 12)
        else: o["r"][k] = nums(v, 12)
    osk[name] = o

hk = {}
for line in open(S + "hk2025.txt", encoding="utf-8").read().strip().split("\n"):
    m, rest = line.split("|")
    m = int(m) - 1
    for p in rest.split(" ")[1:]:
        code, q, v = p.split(":")
        code = code[:7]
        o = hk.setdefault(code, {"q": [None] * 12, "v": [None] * 12})
        o["q"][m] = int(q); o["v"][m] = int(v)

HKNAME = {"0805.21": "柑（含溫州蜜柑）", "0805.29": "其他雜交柑", "0805.90": "其他柑橘", "0808.10": "蘋果", "0808.30": "梨",
          "0810.70": "柿", "0809.30": "桃（含油桃）", "0809.40": "李", "0809.29": "車厘子", "0809.10": "杏", "0806.10": "葡萄",
          "0810.10": "士多啤梨", "0807.19": "蜜瓜", "0807.11": "西瓜", "0804.50": "芒果（含番石榴、山竹）"}

# ---------- mapping rules ----------
D = json.load(open("data.json", encoding="utf-8"))
F = [f["j"] for f in D["fruits"]]
CITRUS_FRUITS = {"みかん", "ハウスみかん", "ぽんかん", "あまなつ", "不知火", "せとか", "その他かんきつ類"}
APPLE = {"ジョナゴールド", "ふじ・早生ふじ", "王林", "シナノゴールド", "その他りんご類"}
PEAR = {"幸水", "豊水", "その他日本なし類", "西洋なし類"}
GRAPE = {"デラウェア", "シャインマスカット", "巨峰", "ピオーネ", "その他ぶどう類"}
MELON = {"アールス", "その他メロン類"}

# ---------- extra rows where another market splits finer than Tokyo ----------
TD, TL, FLOOR = 0.30, 0.02, 5.0   # same rule as build_tokyo25.py (volumes here are in tonnes)
def derive(vals):
    """monthly volumes -> 36-cell season string: >=30% of the row's peak = D; >=2% of the peak or >=5 t = L"""
    pk = max((x or 0) for x in vals)
    s = ""
    for x in vals:
        x = x or 0
        c = "D" if x > 0 and x >= TD * pk else ("L" if x > 0 and (x >= TL * pk or x >= FLOOR) else ".")
        s += c * 3
    return s

def derive36(vals):
    """36 travel-period (旬) volumes -> season string with the same thresholds"""
    v = [x or 0 for x in vals]; pk = max(v)
    return "".join("D" if pk and x >= 0.5 * pk else ("L" if pk and x >= 0.1 * pk else ".") for x in v)

D["rows"] = [r for r in D["rows"] if not r.get("m")]  # idempotent rebuild
FI = {f["j"]: i for i, f in enumerate(D["fruits"])}
EXTRA = []  # (row, explicit mapping)
def add_ngy_pref(fruit, item, label):
    for p, vals in ngy[item]["r"].items():
        if not any(vals): continue
        assert p in D["pref"], p
        EXTRA.append(({"f": FI[fruit], "g": label, "v": label, "r": p, "s": derive(vals), "n": "名古屋推算", "k": 0, "m": "名古屋"},
                      [None, [item], [], [], None, [False, True, False, False, False], []]))
OS_MIN_T = 5.0   # Osaka is a small market fed mostly from western Japan: an origin row needs 5 t a year there
def add_os_pref(fruit, item, label):
    """origin rows for a variety the calendar lists without origins, from Osaka's monthly volumes"""
    for p, vals in osk[item]["r"].items():
        if sum(x or 0 for x in vals) < OS_MIN_T: continue
        assert p in D["pref"], p
        EXTRA.append(({"f": FI[fruit], "g": label, "v": label, "r": p, "s": derive(vals), "n": "大阪推算", "k": 0, "m": "大阪府"},
                      [None, [], [], [], None, [False, False, False, False, True], [item]]))
def add_fk_var(fruit, item, label, group):
    EXTRA.append(({"f": FI[fruit], "g": group, "v": label, "r": "", "s": derive(fk[item]["q"]), "n": "福岡推算", "k": 1, "m": "福岡"},
                  [None, [], [item], [], None, [False, False, True, False, False], []]))
# fruits that Tokyo Seika's calendar does not cover: MAFF 旬別 by origin (top 5 origins per 旬)
def add_maff_fruit(item, fj, fz, cat):
    if cat not in D["cats"]: D["cats"].append(cat)
    ci = D["cats"].index(cat)
    if fj not in FI:
        D["fruits"].append({"j": fj, "z": fz, "c": ci, "u": ""}); FI[fj] = len(D["fruits"]) - 1
    tot = sum(x or 0 for x in maff[item]["t"])
    for p, vals in sorted(maff[item]["r"].items(), key=lambda kv: -sum(x or 0 for x in kv[1])):
        # skip origins that only occasionally enter the top 5 (<2% of volume or <3 旬): too thin to show a season
        if sum(x or 0 for x in vals) < 0.02 * tot or sum(1 for x in vals if x) < 3: continue
        assert p in D["pref"], p
        EXTRA.append(({"f": FI[fj], "g": "全品種", "v": "全品種", "r": p, "s": derive36(vals), "n": "農水省推算", "k": 0, "m": "農水省"},
                      [item, [], [], [], None, [True, False, False, False, False], []]))
# キウイ・ネーブル now come from 大田市場 2025 (build_tokyo25.py); 白鳳 by origin likewise
add_ngy_pref("いちご類", "章姫", "章姫")
add_ngy_pref("いちご類", "さがほのか苺", "さがほのか")
add_fk_var("ふじ・早生ふじ", "サンふじ", "サンふじ", "福岡細分")
add_fk_var("ふじ・早生ふじ", "ふじ", "ふじ（有袋）", "福岡細分")
# varieties the calendar has only as a line without origins: Osaka splits them by origin
for _f, _item, _label in (("その他かんきつ類", "はるみ", "はるみ"), ("その他りんご類", "秋映りんご", "秋映"), ("その他りんご類", "金星", "金星"),
                          ("その他日本なし類", "新興", "新興"), ("その他日本なし類", "南水", "南水"), ("その他ぶどう類", "藤稔", "藤稔"),
                          ("その他メロン類", "赤肉メロン", "赤肉"), ("その他メロン類", "デリシー", "デリシィ")):
    add_os_pref(_f, _item, _label)
# varieties the site did not have at all and Osaka lists as items of their own
for _f, _item in (("かき類", "あたご"), ("かき類", "西条柿"), ("ふじ・早生ふじ", "弘前ふじ"), ("ハウスみかん", "グリーンハウスみかん"),
                  ("ほし柿", "市田柿"), ("ほし柿", "あんぽ柿"), ("その他メロン類", "パパイヤメロン")):
    add_os_pref(_f, _item, _item)
# insert each extra row right after the last row of its fruit
for row, _ in EXTRA:
    idx = [i for i, r in enumerate(D["rows"]) if r["f"] == row["f"]]
    if idx: D["rows"].insert(idx[-1] + 1, row)
    else: D["rows"].append(row)
F = [f["j"] for f in D["fruits"]]
open("data.json", "w", encoding="utf-8").write(json.dumps(D, ensure_ascii=False, separators=(",", ":")))
XMAP = {json.dumps([r["f"], r["g"], r["v"], r["r"]], ensure_ascii=False): m for r, m in EXTRA}
print("extra rows:", len(EXTRA))

def rule(f, g, v, k):
    m = None; n = []; fq = []; t = []; h = []
    name = v  # variety for k=1, group variety for k=0
    if f in CITRUS_FRUITS:
        h = ["0805.21", "0805.29", "0805.90"]
        if f == "みかん":
            m = "みかん"; t = ["みかん"]
            n = {"普通みかん": ["普通うんしゅうみかん"]}.get(g, ["早生うんしゅうみかん"])
            fq = {"普通みかん": ["普通温州"], "早生みかん": ["早生温州"], "極早生みかん": ["極早生"]}[g]
        elif f == "ハウスみかん": m = "みかん"; n = ["ハウスみかん"]; fq = ["ハウスミカン"]; t = ["ハウスみかん"]
        elif f == "ぽんかん": m = "その他雑かん"; n = ["ポンカン"]; fq = ["ポンカン"]; t = ["ぽんかん"]
        elif f == "あまなつ": m = "甘なつみかん"; n = ["あまなつかん"]; fq = ["甘夏柑"]; t = ["甘夏みかん"]
        elif f == "不知火": m = "その他雑かん"; n = ["デコポン"]; fq = ["デコポン"]; t = ["その他の柑橘"]
        elif f == "せとか": m = "その他雑かん"; n = ["その他のかんきつ類"]; fq = ["その他柑橘"]; t = ["その他の柑橘"]
        else:
            m = {"いよかん": "いよかん", "はっさく": "はっさく", "レモン": None}.get(name, "その他雑かん")
            n = {"いよかん": ["いよかん"], "はっさく": ["はっさく"], "レモン": ["レモン"], "清見": ["清見"], "セミノール": ["セミノ－ル"], "きんかん": ["きんかん"]}.get(name, ["その他のかんきつ類"])
            fq = {"いよかん": ["伊予柑"], "はっさく": ["八朔"], "レモン": ["レモン"], "清見": ["清見"], "日向夏": ["日向夏"]}.get(name, ["その他柑橘"])
            t = {"いよかん": ["いよかん"], "はっさく": ["はっさく"], "レモン": ["レモン"], "ぶんたん": ["ぶんたん"]}.get(name, ["その他の柑橘"])
            if name == "レモン": h = []
    elif f in APPLE:
        h = ["0808.10"]
        m = {"ジョナゴールド": "ジョナゴールド", "ふじ": "ふじ", "王林": "王林", "つがる": "つがる"}.get(name, "その他りんご")
        n = {"ジョナゴールド": ["ジョナゴールド"], "ふじ": ["ふじ"], "王林": ["王林"], "つがる": ["津軽"], "紅玉": ["紅玉"], "むつ": ["むつ"], "世界一": ["世界一"]}.get(name, ["その他のりんご"])
        fq = {"ジョナゴールド": ["ジョナゴールド"], "ふじ": ["サンふじ", "ふじ"], "王林": ["王林"], "つがる": ["つがる"], "むつ": ["むつ"]}.get(name, ["その他のリンゴ"])
        t = {"ジョナゴールド": ["ジョナゴールド"], "ふじ": ["ふじ"], "つがる": ["早生りんご"], "紅玉": ["紅玉"], "むつ": ["むつ"]}.get(name, ["その他のりんご"])
    elif f in PEAR:
        h = ["0808.30"]
        if f == "西洋なし類": m = "西洋なし"; n = ["西洋なし"]; fq = ["西洋梨"]; t = ["西洋なし"]
        else:
            m = {"幸水": "幸水", "豊水": "豊水", "新高": "新高", "二十世紀": "二十世紀"}.get(name, "その他なし")
            n = {"幸水": ["幸水"], "豊水": ["豊水"], "新高": ["新高"], "二十世紀": ["二十世紀"]}.get(name, ["その他の赤なし"])
            fq = {"幸水": ["幸水"], "豊水": ["豊水"], "新高": ["新高"], "二十世紀": ["二十世紀"], "新興": ["新興"]}.get(name, ["その他赤梨"])
            t = {"幸水": ["幸水"], "二十世紀": ["二十世紀"]}.get(name, ["その他の赤なし"])
    elif f == "かき類":
        h = ["0810.70"]
        shibu = name in ("平核無", "刀根早生")
        m = "渋がき" if shibu else "甘がき"
        n = {"富有": ["富有がき"], "次郎": ["次郎"], "平核無": ["平核無"], "西村早生": ["西村早生"]}.get(name, ["その他のかき"])
        fq = {"富有": ["冨有柿"], "西村早生": ["西村"]}.get(name, ["渋柿"] if shibu else ["その他甘柿"])
        t = {"富有": ["富有"], "次郎": ["次郎"]}.get(name, ["その他のかき"])
    elif f == "ほし柿":
        fq = ["干柿"]
    elif f == "もも類":
        h = ["0809.30"]; m = "もも"; fq = ["もも"]; t = ["もも"]
        if k == 0 and name == "全品種": n = ["白桃", "その他のもも", "白鳳"]
        elif "白桃" in name: n = ["白桃"]
        elif "白鳳" in name: n = ["白鳳"]
        else: n = ["その他のもも"]
    elif f == "すもも類":
        h = ["0809.40"]; m = "すもも"; n = ["すもも"]; fq = ["すもも"]; t = ["すもも"]
    elif f == "あんず":
        h = ["0809.10"]
    elif f in GRAPE:
        h = ["0806.10"]
        m = {"デラウェア": "デラウェア", "巨峰": "巨峰"}.get(name, "その他ぶどう")
        n = {"デラウェア": ["デラウェア"], "巨峰": ["巨峰"], "ピオーネ": ["ピオ－ネ"], "アレキサンドリア": ["アレキサンドリア"]}.get(name, ["その他のぶどう"])
        fq = {"デラウェア": ["デラウエア"], "巨峰": ["巨峰"], "ピオーネ": ["ピオーネ"]}.get(name, ["その他のぶどう"])
        t = {"デラウェア": ["デラウェア"], "巨峰": ["巨峰"]}.get(name, ["その他のぶどう"])
    elif f == "いちご類":
        h = ["0810.10"]; m = "いちご"; fq = ["その他苺"]; t = ["いちご"]
        if k == 0 and name == "全品種": n = ["紅ほっぺ", "さがほのか苺", "その他のいちご", "章姫", "栃乙女"]
        else: n = {"とちおとめ": ["栃乙女"], "紅ほっぺ": ["紅ほっぺ"]}.get(name, ["その他のいちご"])
    elif f in MELON:
        h = ["0807.19"]
        if f == "アールス": m = "温室メロン"; n = ["ア－ルスメロン"]; fq = ["アールスメロン"]
        else:
            m = {"アンデス": "アンデスメロン"}.get(name, "その他メロン")
            n = {"クインシー": ["クインシーメロン"], "アンデス": ["アンデスメロン"]}.get(name, ["その他のメロン"])
            fq = {"アンデス": ["アンデスメロン"], "赤肉": ["赤肉メロン"]}.get(name, ["その他メロン"])
    elif f == "すいか類":
        h = ["0807.11"]; m = "すいか"
        small = name == "小玉すいか"
        n = ["こだますいか"] if small else ["すいか"]; fq = ["小玉西瓜"] if small else ["西瓜"]; t = ["こだますいか"] if small else ["すいか"]
    elif f == "おうとう":
        h = ["0809.29"]; m = "おうとう"; n = ["おうとう"]; fq = ["桜桃"]; t = ["桜桃"]
    elif f == "びわ": m = "びわ"; n = ["びわ"]; fq = ["枇杷"]; t = ["びわ"]
    elif f == "くり": m = "くり"; n = ["くり"]; fq = ["栗"]; t = ["くり"]
    elif f == "いちじく": n = ["いちぢく"]; fq = ["イチジク"]
    elif f == "マンゴー": n = ["マンゴ－"]; fq = ["マンゴー"]; h = ["0804.50"]
    elif f == "キウイフルーツ": m = "キウイフルーツ"
    elif f == "ネーブルオレンジ": m = "ネーブルオレンジ"
    # validate keys
    for key, src in ((m, maff),):
        if key: assert key in src, ("maff", key)
    for key in n: assert key in ngy, ("ngy", key)
    for key in fq: assert key in fk, ("fk", key)
    for key in t: assert key in tk, ("tk", key)
    h = [c for c in h if c in hk]
    return [m, n, fq, t, h]

# ---------- Osaka: which of its items a site row corresponds to, and whether that is the same thing ----------
OSN = {  # site name -> Osaka item, one to one, per fruit family
    "citrus": {"ぽんかん": "ポンカン（国産）", "あまなつ": "甘なつかん", "不知火": "でこぽん", "せとか": "せとか", "いよかん": "いよかん",
               "はっさく": "はっさくかん", "レモン": "レモン（国産）", "河内晩柑": "河内晩かん", "セミノール": "セミノール", "清見": "清見オレンジ",
               "ぶんたん": "文旦", "きんかん": "きんかん", "はるみ": "はるみ", "日向夏": "日向夏"},
    "apple": {"ジョナゴールド": "ジョナゴ－ルド", "ふじ": "ふじ", "王林": "王林", "シナノゴールド": "シナノゴールド", "つがる": "つがる", "紅玉": "紅玉",
              "シナノスイート": "シナノスウィート", "むつ": "むつ", "世界一": "世界一", "秋映": "秋映りんご", "金星": "金星"},
    "pear": {"幸水": "幸水", "豊水": "豊水", "新高": "新高", "二十世紀": "二十世紀", "新興": "新興", "南水": "南水"},
    "kaki": {"富有": "富有柿", "次郎": "次郎柿", "西村早生": "西村早生", "筆柿": "筆柿"},
    "grape": {"デラウェア": "デラウェア", "シャインマスカット": "シャインマスカット", "巨峰": "巨峰", "ピオーネ": "ピオーネ", "アレキサンドリア": "アレキサンドリア",
              "甲斐路": "甲斐路", "ナガノパープル": "ナガノパープル", "藤稔": "藤稔"},
    "melon": {"貴味": "貴味メロン", "クインシー": "クインシー", "アンデス": "アンデスメロン", "プリンス": "プリンスメロン", "アムス": "アムスメロン",
              "赤肉": "赤肉メロン", "デリシィ": "デリシー"},
}
OS_SIMPLE = {"びわ": "びわ", "くり": "くり", "いちじく": "いちぢく", "マンゴー": "マンゴー（国産）", "ブルーベリー": "ブルーベリー",
             "キウイフルーツ": "キーウィ（国産）", "パインアップル": "パイナップル（国産）", "ネーブルオレンジ": "ネーブル"}
def os_rule(f, g, v, k):
    """-> (Osaka items, exact?). exact = the items are this row's variety and nothing else, so the row panel may show them."""
    one = lambda fam: OSN[fam].get(v)
    if f == "みかん": return ["みかん"], False                       # Osaka does not split 極早生 / 早生 / 普通
    if f == "ハウスみかん": return ["ハウスみかん", "グリーンハウスみかん"], True
    if f in CITRUS_FRUITS: return ([one("citrus")], True) if one("citrus") else (["その他かんきつ類"], False)
    if f in APPLE:
        if one("apple"): return [one("apple")], True
        return (["弘前ふじ", "昂林"], False) if v == "早生ふじ" else (["その他りんご"], False)
    if f in PEAR:
        if f == "西洋なし類": return ["ようなし"], v == "全品種"
        return ([one("pear")], True) if one("pear") else (["その他赤なし", "その他青なし"], False)
    if f == "かき類":
        if one("kaki"): return [one("kaki")], True
        return (["平たね無柿"], False) if v in ("平核無", "刀根早生") else (["その他柿", "その他脱しぶ柿"], False)   # 平たね無柿 = 平核無 + 刀根早生
    if f == "ほし柿": return ["あんぽ柿", "市田柿", "ころ柿", "その他干柿"], True
    if f == "もも類": return (["ネクタリン"], True) if v == "ネクタリン" else (["もも"], v == "全品種")
    if f == "すもも類": return (["プルーン"], True) if v == "プルーン" else (["すもも"], v == "全品種")
    if f in GRAPE: return ([one("grape")], True) if one("grape") else (["その他ぶどう"], False)
    if f == "いちご類": return ["いちご（国産）"], v == "全品種"
    if f == "おうとう": return ["さくらんぼ（国産）"], v == "全品種"
    if f == "アールス": return ["メロン（国産）"], False              # very likely Earl's type, but the report does not say so
    if f == "その他メロン類": return ([one("melon")], True) if one("melon") else (["その他メロン（国産）"], False)
    if f == "すいか類": return (["こだますいか"] if v == "小玉すいか" else ["すいか"]), True
    if f in OS_SIMPLE: return [OS_SIMPLE[f]], True
    return [], False

VAR_ONLY = {"もも類", "すもも類", "おうとう", "いちご類", "西洋なし類"}  # fruits whose total-level item is only exact for the 全品種 group
def exact(f, g, v, k, res):
    m, n, fq, t, h = res
    other = lambda x: x.startswith("その他") or x.startswith("他の")
    alias = {"赤肉メロン": "赤肉", "富有がき": "富有", "津軽": "つがる", "栃乙女": "とちおとめ"}
    def var_exact(items):  # variety rows (no region): only an item that is exactly this variety
        return len(items) == 1 and alias.get(items[0], items[0]) == v
    # MAFF
    if not m or other(m) or f in ("みかん", "ハウスみかん") or m in ("甘がき", "渋がき"): em = False
    elif k == 1: em = False
    elif f in VAR_ONLY: em = v == "全品種"
    elif f == "すいか類": em = v == "すいか"
    else: em = True
    # Nagoya
    if not n: en = False
    elif k == 1: en = var_exact(n)
    elif len(n) == 1 and other(n[0]): en = False
    elif n == ["早生うんしゅうみかん"] and g == "極早生みかん": en = False
    elif f in VAR_ONLY: en = v == "全品種" or (f == "いちご類" and n in (["栃乙女"], ["紅ほっぺ"])) or (f == "もも類" and v == "白鳳")
    else: en = True
    # Fukuoka (row level shows only the prefecture's annual figure)
    if not fq: ef = False
    elif k == 1: ef = var_exact(fq)
    elif fq == ["その他苺"]: ef = v == "全品種"
    elif any(other(x) for x in fq) or fq == ["渋柿"]: ef = False
    elif f in VAR_ONLY: ef = v == "全品種"
    else: ef = True
    # Tokushima
    if not t: et = False
    elif k == 1: et = var_exact(t)
    elif any(other(x) for x in t) or t in (["みかん"], ["早生りんご"]): et = False
    elif f in VAR_ONLY: et = v == "全品種"
    else: et = True
    return [em, en, ef, et]

combos, cidx, rowmap = [], {}, []
for r in D["rows"]:
    f = F[r["f"]]
    if r.get("m"):
        res = list(XMAP[json.dumps([r["f"], r["g"], r["v"], r["r"]], ensure_ascii=False)])
        try: res[4] = rule(f, "", "", 0)[4]  # HK code of the fruit
        except Exception: res[4] = []
    else:
        res = rule(f, r["g"], r["v"], r["k"])
        o, eo = os_rule(f, r["g"], r["v"], r["k"])
        for key in o: assert key in osk, ("osaka", key)
        res = res + [exact(f, r["g"], r["v"], r["k"], res) + [eo], o]
    key = json.dumps(res, ensure_ascii=False)
    if key not in cidx:
        cidx[key] = len(combos); combos.append(res)
    rowmap.append(cidx[key])

# keep only items referenced
used_m = {c[0] for c in combos if c[0]}
used_n = {x for c in combos for x in c[1]}
used_f = {x for c in combos for x in c[2]}
used_t = {x for c in combos for x in c[3]}
used_h = {x for c in combos for x in c[4]}
used_o = {x for c in combos for x in c[6]}

def rnd(a):
    if a is None: return None
    return [None if x is None else (round(x, 1) if abs(x) >= 1 else round(x, 2)) for x in a]

out = {
    "maff": {k: {"t": rnd(v["t"]), "p": v["p"], "r": {p: rnd(a) for p, a in v["r"].items()}} for k, v in maff.items() if k in used_m},
    "ngy": {k: {"t": rnd(v["t"]), "p": v["p"], "r": {p: rnd(a) for p, a in v["r"].items()}} for k, v in ngy.items() if k in used_n},
    "fk": {k: v for k, v in fk.items() if k in used_f},
    "tk": {k: {"t": rnd(v["t"]), "r": {p: rnd(a) for p, a in v["r"].items()}} for k, v in tk.items() if k in used_t},
    "os": {k: {"t": rnd(v["t"]), "r": {p: rnd(a) for p, a in v["r"].items()}} for k, v in osk.items() if k in used_o},
    "hk": {k: v for k, v in hk.items() if k in used_h},
    "hkName": {k: HKNAME[k] for k in sorted(used_h)},
    "combos": combos, "row": rowmap,
}
# 大田市場 (東京都 市場統計情報, newest 12 months): per-row monthly tonnes behind the calendar, and per-fruit item totals
OTA = json.load(open("ota.json", encoding="utf-8"))
WIN = json.load(open("src/tokyo_window.json", encoding="utf-8"))
out["otaP"] = WIN["label"]   # the period those 12 months cover, e.g. 2025年12月–2026年11月 (or just 2026 for a calendar year)
_a, _b = WIN["months"][0], WIN["months"][-1]
out["otaS"] = WIN["label"] if "年" not in WIN["label"] else f"{_a[:4]}/{int(_a[4:])}–{_b[:4]}/{int(_b[4:])}"   # short form for narrow labels
out["ota"] = [None if (r["k"] or r.get("m")) else (lambda o: o and [o["v"], o["sh"], o["it"]])(OTA["rows"].get(f"{F[r['f']]}|{r['g']}|{r['r']}")) for r in D["rows"]]
out["otaF"] = [OTA["fruit"].get(fj, []) for fj in F]
assert all(o for r, o in zip(D["rows"], out["ota"]) if r["k"] == 0 and not r.get("m"))
s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
open("cmp.json", "w", encoding="utf-8").write(s)
print("rows", len(rowmap), "combos", len(combos), "bytes", len(s.encode()))
print("unmapped maff rows:", sum(1 for i in rowmap if not combos[i][0]))
print("exact flags (maff,ngy,fk,tk,osaka) true counts:", [sum(1 for i in rowmap if combos[i][5][j]) for j in range(5)])
print("no-any rows:", [F[r["f"]] + "/" + r["v"] for r, i in zip(D["rows"], rowmap) if not any(combos[i][1:5]) and not combos[i][0] and not combos[i][6]][:20])
print("osaka: items used", len(used_o), "of", len(osk), "| not used:", sorted(set(osk) - used_o, key=lambda k: -sum(x or 0 for x in osk[k]["t"])))
print("osaka: site groups with no Osaka item:", sorted({F[r["f"]] + "/" + (r["v"] if r["k"] else r["g"]) for r, i in zip(D["rows"], rowmap) if not combos[i][6]}))
# region coverage checks
cov = {"maff": 0, "ngy": 0, "fk": 0, "tk": 0, "os": 0}
nreg = 0
for r, i in zip(D["rows"], rowmap):
    if not r["r"]: continue
    nreg += 1; c = combos[i]; p = r["r"]
    if c[0] and p in maff[c[0]]["r"]: cov["maff"] += 1
    if any(p in ngy[x]["r"] for x in c[1]): cov["ngy"] += 1
    if any(p in fk[x]["a"] for x in c[2]): cov["fk"] += 1
    if any(p in tk[x]["r"] for x in c[3]): cov["tk"] += 1
    if c[5][4] and any(p in osk[x]["r"] for x in c[6]): cov["os"] += 1
print("region rows", nreg, "with pref-level data:", cov)
