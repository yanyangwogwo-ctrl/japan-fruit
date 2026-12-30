# Build index.html from page.html + data.json + romaji.json + icon mapping.
import json, re, os

W = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(W, "..", "icons")
d = json.load(open(f"{W}/data.json", encoding="utf-8"))
ro = json.load(open(f"{W}/romaji.json", encoding="utf-8"))
d["ro"] = {k: [v["ro"], v["acc"]] for k, v in ro.items()}

# ---- icon IDs and their Japanese names ----
ID2NAME = dict(re.findall(r"^([a-z]+(?:-[a-z]+)*) — (.+)$", open(f"{W}/icon_ids.txt", encoding="utf-8").read(), re.M))
have = {f[:-5] for f in os.listdir(ICONS) if f.endswith(".webp")}
assert have <= set(ID2NAME), (have - set(ID2NAME))  # icons still to be drawn are allowed

N2I = {}  # "fruit|name" or "name" -> id
for i, n in ID2NAME.items():
    N2I[n] = i
SCOPED = {"かき類|ふじ": "kaki-fuji", "ふじ・早生ふじ|ふじ": "apple-san-fuji"}
ALIAS = {"貴味": "melon-takami", "赤肉": "melon-akaniku", "紅まどんな（愛媛果試第28号）": "citrus-beni-madonna",
         "すいか": "watermelon-suika", "ラ・フランス": "pear-seiyo-nashi",
         "弘前ふじ": "apple-wase-fuji", "市田柿": "kaki-hoshigaki"}
for k in list(N2I):
    if k in ("ふじ（柿）",): del N2I[k]
N2I.pop("ふじ", None)
N2I.update(ALIAS)

FRUIT = {"みかん": "citrus-wase-mikan", "その他かんきつ類": "citrus-iyokan", "ふじ・早生ふじ": "apple-san-fuji",
         "その他りんご類": "apple-tsugaru", "その他日本なし類": "pear-niitaka", "西洋なし類": "pear-seiyo-nashi",
         "かき類": "kaki-fuyu", "もも類": "peach-hakuho", "すもも類": "plum-oishi-wase", "あんず": "apricot-shinshu",
         "その他ぶどう類": "grape-suchuben", "いちご類": "strawberry-tochiotome", "その他メロン類": "melon-andesu",
         "すいか類": "watermelon-suika", "おうとう": "cherry-sato-nishiki", "びわ": "loquat-mogi", "くり": "chestnut-tanba",
         "いちじく": "fig-masui-dauphine", "マンゴー": "mango-miyazaki", "ブルーベリー": "blueberry", "ほし柿": "kaki-hoshigaki", "キウイフルーツ": "kiwi", "ネーブルオレンジ": "citrus-navel", "パインアップル": "pineapple", "ゆず": "citrus-yuzu", "グレープフルーツ": "citrus-grapefruit", "バレンシアオレンジ": "citrus-valencia", "パパイヤ": "papaya", "バナナ": "banana"}
CAT = {"柑橘類": "citrus-wase-mikan", "蘋果": "apple-san-fuji", "日本梨": "pear-kosui", "西洋梨": "pear-seiyo-nashi", "柿": "kaki-fuyu", "桃": "peach-hakuho",
       "李": "plum-oishi-wase", "杏": "apricot-shinshu", "提子": "grape-shain-masukatto", "士多啤梨": "strawberry-tochiotome",
       "蜜瓜": "melon-arusu", "西瓜": "watermelon-suika", "車厘子": "cherry-sato-nishiki", "枇杷": "loquat-mogi",
       "栗子": "chestnut-tanba", "無花果": "fig-masui-dauphine", "芒果": "mango-miyazaki", "藍莓": "blueberry", "奇異果": "kiwi", "菠蘿": "pineapple", "木瓜": "papaya", "香蕉": "banana"}

def look(fj, name):
    if not name: return None
    k = f"{fj}|{name}"
    if k in SCOPED: return SCOPED[k]
    n = name[1:] if name.startswith("H") and name[1:] in N2I else name
    return N2I.get(n)

ic = {"f": [], "c": [], "n": {}}
for f in d["fruits"]:
    i = FRUIT.get(f["j"]) or look(f["j"], f["j"])
    assert i in ID2NAME, f["j"]
    ic["f"].append(i if i in have else None)
for c in d["cats"]:
    assert CAT[c] in ID2NAME, c
    ic["c"].append(CAT[c] if CAT[c] in have else None)
miss = set()
for r in d["rows"]:
    fj = d["fruits"][r["f"]]["j"]
    for nm in ([r["g"]] + ([r["v"]] if r["k"] or r.get("m") else [])):
        i = look(fj, nm)
        if i and i in have: ic["n"][f"{fj}|{nm}"] = i   # an icon that is specified but not drawn yet shows nothing
        elif i: miss.add(f"{fj}|{nm} (待畫 {i})")
        elif nm not in (fj, "全品種") and not nm.startswith(("品種", "その他", "其他", "福岡細分")): miss.add(f"{fj}|{nm}")
d["ic"] = ic
used = set(ic["f"]) | set(ic["c"]) | set(ic["n"].values())
if __name__ == "__main__":
    print("unmapped names:", sorted(miss))
    print("icons never used:", sorted(have - used)); print("icons still missing:", sorted(set(ID2NAME) - have))
p = open(f"{W}/page.html", encoding="utf-8").read()
s = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
assert "<" not in s
out = p.replace("__DATA__", s)
open(f"{W}/index.html", "w", encoding="utf-8").write(out)
open(f"{W}/t.js", "w", encoding="utf-8").write(re.findall(r"<script>(.*?)</script>", out, re.S)[-1])
