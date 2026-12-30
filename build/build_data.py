import json, re, collections

FOLDER02 = {"seiyonashi","kaki","momo","sumomo","anzu","ichigo","suika","outou","biwa","kuri","ichijiku","mango","blueberry","hoshigaki"}
CATS = [
  ("柑橘類", ["mikanrui","housemikan","ponkan","amanatsu","siranui","setoka","sonotakankitsurui"]),
  ("蘋果", ["jonagold","fujiwasefuji","orin","sinanogold","sonotaringorui-1"]),
  ("日本梨", ["kosui","hosui","sonotanihonnashi-1"]),
  ("西洋梨", ["seiyonashi"]),
  ("柿", ["kaki","hoshigaki"]),
  ("桃", ["momo"]),
  ("李", ["sumomo"]),
  ("杏", ["anzu"]),
  ("提子", ["delaware","shinemuscat","kyoho","pione","sonotabudorui"]),
  ("士多啤梨", ["ichigo"]),
  ("蜜瓜", ["earls","sonotamelon"]),
  ("西瓜", ["suika"]),
  ("車厘子", ["outou"]),
  ("枇杷", ["biwa"]),
  ("栗子", ["kuri"]),
  ("無花果", ["ichijiku"]),
  ("芒果", ["mango"]),
  ("藍莓", ["blueberry"]),
]
ZH = {
 "みかん":"溫州蜜柑","ハウスみかん":"溫室蜜柑","ぽんかん":"椪柑","あまなつ":"甘夏","不知火":"不知火（丑柑）","せとか":"瀨戶香",
 "その他かんきつ類":"其他柑橘","ジョナゴールド":"Jonagold 蘋果","ふじ・早生ふじ":"富士蘋果","王林":"王林蘋果","シナノゴールド":"信濃金蘋果",
 "その他りんご類":"其他蘋果","幸水":"幸水梨","豊水":"豐水梨","その他日本なし類":"其他日本梨","西洋なし類":"西洋梨","かき類":"柿",
 "もも類":"桃","すもも類":"李","あんず":"杏","デラウェア":"Delaware 葡萄","シャインマスカット":"晴王（麝香葡萄）","巨峰":"巨峰提子",
 "ピオーネ":"Pione 葡萄","その他ぶどう類":"其他葡萄","いちご類":"士多啤梨","アールス":"網紋蜜瓜（Earl's）","その他メロン類":"其他蜜瓜",
 "すいか類":"西瓜","おうとう":"車厘子（櫻桃）","びわ":"枇杷","くり":"栗子","いちじく":"無花果","マンゴー":"芒果","ブルーベリー":"藍莓","ほし柿":"柿乾",
}
# Sections that are the all-variety total for a fruit
TOTAL = {"もも産地別":"全品種","すもも産地別":"全品種","いちご類":"全品種","おうとう":"全品種"}
# Section headers for variety (品種) tables
VSEC = {"もも品種別":"品種別","すもも品種別":"品種別","おうとう品種別":"品種別",
        "その他かんきつ":"其他品種","その他りんご":"其他品種","その他なし":"其他品種","その他かき":"其他品種",
        "その他いちご":"其他品種","その他メロン":"其他品種","その他ぶどう":"其他品種"}

PREF = "北海道 青森 岩手 宮城 秋田 山形 福島 茨城 栃木 群馬 埼玉 千葉 東京 神奈川 新潟 富山 石川 福井 山梨 長野 岐阜 静岡 愛知 三重 滋賀 京都 大阪 兵庫 奈良 和歌山 鳥取 島根 岡山 広島 山口 徳島 香川 愛媛 高知 福岡 佐賀 長崎 熊本 大分 宮崎 鹿児島 沖縄".split()
AREA = [("北海道・東北",0,7),("關東",7,14),("中部",14,23),("近畿",23,30),("中國・四國",30,39),("九州・沖繩",39,47)]

key2cat = {}
for ci,(c,keys) in enumerate(CATS):
    for k in keys: key2cat[k]=ci

rows=[]; fruits=collections.OrderedDict()
for line in open("raw.txt",encoding="utf-8").read().strip().split("\n"):
    file,fruit,page,sec,hdr,label,cells,rem = line.split("|")
    key = file.replace("fruit_","").replace(".pdf","")
    url = f"https://www.tokyo-seika.co.jp/corp/wp-content/uploads/2022/{'02' if key in FOLDER02 else '03'}/{file}"
    if fruit not in fruits:
        fruits[fruit] = {"j":fruit,"z":ZH[fruit],"c":key2cat[key],"u":url}
    fi = list(fruits).index(fruit)
    if hdr=="産地":
        variety = TOTAL.get(sec, sec or fruit)
        if sec=="" : variety = fruit
        region = label
        grp = variety
    else:
        variety = label; region = ""; grp = VSEC.get(sec, sec)
    assert region=="" or region in PREF, region
    rows.append({"f":fi,"g":grp,"v":variety,"r":region,"s":cells,"n":rem,"k":0 if hdr=="産地" else 1})

# order fruits by category, keep source order within a category; rows follow their fruit
fl=list(fruits.values()); order=sorted(range(len(fl)), key=lambda i:(fl[i]["c"], i)); newidx={o:n for n,o in enumerate(order)}
fl=[fl[o] for o in order]
for r in rows: r["f"]=newidx[r["f"]]
rows=[r for _,r in sorted(enumerate(rows), key=lambda t:(t[1]["f"], t[0]))]
data={"fruits":fl,"cats":[c for c,_ in CATS],"pref":PREF,"area":AREA,"rows":rows}
open("data.json","w",encoding="utf-8").write(json.dumps(data,ensure_ascii=False,separators=(",",":")))
print(len(rows), len(fruits), len(json.dumps(data,ensure_ascii=False)))
used=sorted({r["r"] for r in rows if r["r"]}, key=PREF.index); print(len(used), used)
