# Main growing prefectures for the variety lines that have no origin rows, from 農水省「特産果樹生産動態等調査」令和5年産 (2023)
# cultivated area (extract_tokusan.py -> src/tokusan_r5.json). Run after build_cmp.py.
# Main origin = a prefecture with 10% or more of the variety's national area, at most three.
# Area is not shipments, so this only adds a text label (row field "o"); the season cells are untouched.
import json
D = json.load(open("data.json", encoding="utf-8"))
T = json.load(open("src/tokusan_r5.json", encoding="utf-8"))
F = [f["j"] for f in D["fruits"]]
MAP = {  # (site fruit, site variety) -> (survey table, survey name)
    ("その他かんきつ類", "はまさき"): ("かんきつ類", "レイコウ（麗紅）"), ("その他かんきつ類", "甘平"): ("かんきつ類", "カンペイ（甘平）"),
    ("その他かんきつ類", "はるか"): ("かんきつ類", "ハルカ（はるか）"), ("その他かんきつ類", "はるみ"): ("かんきつ類", "ハルミ（はるみ）"),
    ("その他かんきつ類", "はれひめ"): ("かんきつ類", "ハレヒメ（はれひめ）"), ("その他かんきつ類", "南津海"): ("かんきつ類", "ナツミ（南津海）"),
    ("その他かんきつ類", "日向夏"): ("かんきつ類", "ヒュウガナツ（日向夏）"),
    ("その他りんご類", "トキ"): ("りんご", "トキ"), ("その他りんご類", "秋映"): ("りんご", "秋映"), ("その他りんご類", "きおう早生"): ("りんご", "きおう"),
    ("その他りんご類", "ぐんま名月"): ("りんご", "ぐんま名月"), ("その他りんご類", "金星"): ("りんご", "金星"), ("その他りんご類", "シナノリップ"): ("りんご", "シナノリップ"),
    ("その他日本なし類", "新興"): ("日本なし", "新興"), ("その他日本なし類", "にっこり"): ("日本なし", "にっこり"), ("その他日本なし類", "南水"): ("日本なし", "南水"),
    ("かき類", "太秋"): ("かき", "太秋"), ("かき類", "筆柿"): ("かき", "筆柿"),
    # かき類/ふじ is left out on purpose: the survey lumps 富士 with 甲州百目 and 蜂屋, so its prefectures are not those of 富士柿
    ("もも類", "日川白鳳"): ("もも｛生食用｝", "日川白鳳"), ("もも類", "浅間白桃"): ("もも｛生食用｝", "浅間白桃"),
    ("もも類", "まどか"): ("もも｛生食用｝", "まどか"), ("もも類", "加納岩白桃"): ("もも｛生食用｝", "加納岩白桃"),
    ("すもも類", "大石早生"): ("すもも", "大石早生すもも"), ("すもも類", "ソルダム"): ("すもも", "ソルダム"), ("すもも類", "太陽"): ("すもも", "太陽"),
    ("すもも類", "サマーエンジェル"): ("すもも", "サマーエンジェル"), ("すもも類", "貴陽"): ("すもも", "貴陽"), ("すもも類", "サンセプト"): ("すもも", "サンセプト"),
    ("すもも類", "サンルージュ"): ("すもも", "サンルージュ"), ("すもも類", "秋姫"): ("すもも", "秋姫"),
    ("その他ぶどう類", "スチューベン"): ("ぶどう｛生食用｝", "スチューベン"), ("その他ぶどう類", "藤稔"): ("ぶどう｛生食用｝", "藤稔"),
    ("おうとう", "佐藤錦"): ("おうとう", "佐藤錦"), ("おうとう", "紅秀峰"): ("おうとう", "紅秀峰"),
    ("おうとう", "高砂"): ("おうとう", "高砂"), ("おうとう", "紅さやか"): ("おうとう", "紅さやか"),
}
n = 0; none = []
for r in D["rows"]:
    r.pop("o", None)
    if r["k"] != 1 or r.get("m"): continue
    v = r["v"][1:] if r["v"][:1] == "H" and F[r["f"]] == "おうとう" else r["v"]     # greenhouse cherries: same variety
    key = MAP.get((F[r["f"]], v))
    if not key: none.append(F[r["f"]] + "/" + r["v"]); continue
    d = T[key[0]][key[1]]; tot = d["total"]
    main = [(p, a / tot) for p, a in sorted(d["pref"].items(), key=lambda x: -x[1]) if a / tot >= 0.10][:3]
    assert main and all(p in D["pref"] for p, _ in main), key
    r["o"] = "、".join(f"{p} {round(s * 100)}%" for p, s in main); n += 1
open("data.json", "w", encoding="utf-8").write(json.dumps(D, ensure_ascii=False, separators=(",", ":")))
print("origin labels:", n, "| variety lines without one:", len(none), none)
