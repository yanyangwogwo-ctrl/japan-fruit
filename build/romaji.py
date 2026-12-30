# Readings (kana, spaces = word breaks) and OJAD accent nucleus marks (ꜜ after the nucleus mora).
# None in ACC = OJAD result unreliable (two nuclei / misread / ambiguous) -> romaji only.
import json, unicodedata

# name -> (reading with ꜜ if accent known, or plain reading)
R = {
 # fruit titles (core word)
 "みかん":"みꜜかん","ハウスみかん":"はうす みꜜかん","ぽんかん":"ぽんかꜜん","あまなつ":"あまなつ","不知火":"しらぬい","せとか":"せꜜとか",
 "その他かんきつ類":"かんきつ","ジョナゴールド":"じょな ごꜜーるど","ふじ・早生ふじ":"ふꜜじ ・ わせ ふꜜじ","王林":"おうりん","シナノゴールド":"しなの ごꜜーるど",
 "その他りんご類":"りんご","幸水":"こうすい","豊水":"ほうすい","その他日本なし類":"にほん なꜜし","西洋なし類":"せいよう なꜜし","かき類":"かき",
 "もも類":"もも","すもも類":"すもも","あんず":"あんず","デラウェア":"でらうぇꜜあ","シャインマスカット":"しゃいん ますかꜜっと","巨峰":"きょほう",
 "ピオーネ":"ぴおꜜーね","その他ぶどう類":"ぶどう","いちご類":"いちご","アールス":"あꜜーるす","その他メロン類":"めꜜろん","すいか類":"すいか",
 "おうとう":"おうとう","びわ":"びꜜわ","くり":"くり","いちじく":"いちꜜじく","マンゴー":"まꜜんごー","ブルーベリー":"ぶるー べꜜりー","ほし柿":"ほしꜜがき",
 # groups
 "普通みかん":"ふつう みꜜかん","早生みかん":"わせ みꜜかん","極早生みかん":"ごく わせ みかん?","ふじ":"ふꜜじ","早生ふじ":"わせ ふꜜじ",
 "いよかん":"いよꜜかん","はっさく":"はっさく","レモン":"れꜜもん","河内晩柑":"かわち ばꜜんかん","セミノール":"せみのꜜーる","清見":"きꜜよみ",
 "ぶんたん":"ぶんたん","きんかん":"きんかꜜん","カラ":"から?","紅まどんな":"べに まどんな?","紅まどんな（愛媛果試第28号）":"べに まどんな?",
 "つがる":"つꜜがる","紅玉":"こうぎょく","シナノスイート":"しなの すいꜜーと","むつ":"むꜜつ","世界一":"せꜜかい いち","新高":"にꜜいたか",
 "二十世紀":"にじっせいき","あきづき":"あきづき","富有":"ふゆう","西村早生":"にしむら わꜜせ","次郎":"じꜜろう","平核無":"ひら たねなꜜし",
 "刀根早生":"とね わꜜせ","プルーン":"ぷるꜜーん","アレキサンドリア":"あれきさんどꜜりあ","甲斐路":"かいꜜじ","ナガノパープル":"ながの ぱꜜーぷる",
 "とちおとめ":"とちおꜜとめ","あまおう":"あまおう","紅ほっぺ":"べに ほっぺ?","貴味":"たかみ?","クインシー":"くいꜜんしー","アンデス":"あꜜんです",
 "すいか":"すいか","小玉すいか":"こだま すꜜいか",
 # varieties
 "はまさき":"はまꜜさき","甘平":"かんぺい?","はるか":"はꜜるか","はるみ":"はるみ","はれひめ":"はれひꜜめ","南津海":"なつみ","日向夏":"ひゅうが なꜜつ",
 "トキ":"とꜜき","秋映":"あきばえ","きおう早生":"きおう わꜜせ","ぐんま名月":"ぐんま めꜜいげつ","金星":"きんせい","シナノリップ":"しなの りꜜっぷ",
 "新興":"しんこう","にっこり":"にっこꜜり","南水":"なんすꜜい","太秋":"たいしゅꜜう","筆柿":"ふでがき","白鳳":"はꜜくほう","あかつき":"あかつき",
 "日川白鳳":"ひかわ はꜜくほう","なつっこ":"なつꜜっこ","川中島白桃":"かわなかじま はꜜくとう","浅間白桃":"あさま はꜜくとう","まどか":"まꜜどか",
 "加納岩白桃":"かのういわ はꜜくとう","大石早生":"おおいし わꜜせ","ソルダム":"そꜜるだむ","太陽":"たꜜいよう","サマーエンジェル":"さまー えꜜんじぇる",
 "貴陽":"きꜜよう","サンセプト":"さんせꜜぷと","サンルージュ":"さんるꜜーじゅ","秋姫":"あきひꜜめ","スチューベン":"すちゅーべん","藤稔":"ふじみꜜのり",
 "いちごさん":"いちごさん","ゆうべに":"ゆうべꜜに","スカイベリー":"すかい べꜜりー","きらぴ香":"きらぴか?","とちあいか":"とちあꜜいか",
 "やよいひめ":"やよいひꜜめ","恋みのり":"こいみꜜのり","淡雪":"あわꜜゆき","ゆめのか":"ゆめꜜのか","すずあかね":"すずあꜜかね","もういっこ":"もう いっこ?",
 "赤肉":"あかにく","クラウン":"くらꜜうん","ルピアレッド":"るぴあ れꜜっど","レノン":"れꜜのん","オトメ":"おとꜜめ","デリシィ":"でりしぃ",
 "佐藤錦":"さとう にꜜしき","H佐藤錦":"さとう にꜜしき","紅秀峰":"べに しゅうほう?","H紅秀峰":"べに しゅうほう?","高砂":"たかさご","H高砂":"たかさご",
 "紅さやか":"べに さやか?","H紅さやか":"べに さやか?",
 "ラ・フランス":"ら ふらんす?","プリンス":"ぷりんす?","アムス":"あむす?","ネクタリン":"ねくたりん?",
 "あたご":"あたご?","西条柿":"さいじょうがき?","弘前ふじ":"ひろさき ふじ?","グリーンハウスみかん":"ぐりーん はうす みかん?","市田柿":"いちだがき?","あんぽ柿":"あんぽがき?","パパイヤメロン":"ぱぱいや めろん?",
 "章姫":"あきひめ?","キウイフルーツ":"きうい ふるーつ?","パインアップル":"ぱいんあっぷる?","ゆず":"ゆꜜず","グレープフルーツ":"ぐれーぷ ふるーつ?","バレンシアオレンジ":"ばれんしあ おれんじ?","パパイヤ":"ぱぱいや?","バナナ":"ばꜜなな","ネーブルオレンジ":"ねーぶる おれんじ?","さがほのか":"さがほのか?","サンふじ":"さん ふじ?","ふじ（有袋）":"ふꜜじ",
}

def kata2hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)

BASE = {}
rows = """あ a い i う u え e お o か ka き ki く ku け ke こ ko さ sa し shi す su せ se そ so た ta ち chi つ tsu て te と to
な na に ni ぬ nu ね ne の no は ha ひ hi ふ fu へ he ほ ho ま ma み mi む mu め me も mo や ya ゆ yu よ yo ら ra り ri る ru れ re ろ ro
わ wa を o が ga ぎ gi ぐ gu げ ge ご go ざ za じ ji ず zu ぜ ze ぞ zo だ da ぢ ji づ zu で de ど do ば ba び bi ぶ bu べ be ぼ bo
ぱ pa ぴ pi ぷ pu ぺ pe ぽ po""".split()
for i in range(0, len(rows), 2): BASE[rows[i]] = rows[i + 1]
YOON = {"きゃ":"kya","きゅ":"kyu","きょ":"kyo","しゃ":"sha","しゅ":"shu","しょ":"sho","ちゃ":"cha","ちゅ":"chu","ちょ":"cho","にゃ":"nya","にゅ":"nyu","にょ":"nyo",
        "ひゃ":"hya","ひゅ":"hyu","ひょ":"hyo","みゃ":"mya","みゅ":"myu","みょ":"myo","りゃ":"rya","りゅ":"ryu","りょ":"ryo","ぎゃ":"gya","ぎゅ":"gyu","ぎょ":"gyo",
        "じゃ":"ja","じゅ":"ju","じょ":"jo","びゃ":"bya","びゅ":"byu","びょ":"byo","ぴゃ":"pya","ぴゅ":"pyu","ぴょ":"pyo","うぇ":"we","じぇ":"je","しぃ":"shii","ちゅ":"chu"}
MAC = {"a":"ā","i":"ī","u":"ū","e":"ē","o":"ō"}

def morae(s):
    out = []; i = 0
    while i < len(s):
        if s[i:i+2] in YOON: out.append(s[i:i+2]); i += 2
        else: out.append(s[i]); i += 1
    return out

def romanize(reading):
    """reading: kana with spaces and optional ꜜ after the accent-nucleus mora.
    ꜜ is written after the syllable carrying the nucleus (a long vowel, ん or diphthong い stays in that syllable);
    before a doubled consonant (っ) it stays before the consonant."""
    words = []
    for w in kata2hira(reading).split(" "):
        if w == "・": words.append("·"); continue
        ms = morae(w); toks = []
        for j, m in enumerate(ms):
            if m == "ꜜ": toks[-1]["acc"] = True; continue
            nxt = next((x for x in ms[j+1:] if x != "ꜜ"), "")
            nr = YOON.get(nxt) or BASE.get(nxt, "")
            prev = toks[-1] if toks else None
            if m == "っ": toks.append({"r": "t" if nr.startswith("ch") else nr[:1], "k": "q"}); continue
            if m == "ん": toks.append({"r": "n'" if nr and nr[0] in "aiueoy" else "n", "k": "n"}); continue
            if m == "ー":
                prev["r"] = prev["r"][:-1] + MAC[prev["r"][-1]]; continue
            if prev and prev["k"] == "v" and ((m == "う" and prev["r"][-1] in "ou") or (m == "お" and prev["r"][-1] == "o")):
                prev["r"] = prev["r"][:-1] + MAC[prev["r"][-1]]; continue
            if prev and prev["k"] == "v" and m == "い" and prev["r"][-1] in "aeo":
                toks.append({"r": "i", "k": "i2"}); continue
            r = YOON.get(m) or BASE.get(m)
            assert r is not None, (reading, m)
            toks.append({"r": r, "k": "v"})
        # move nucleus mark onto a following ん / diphthong い (same syllable)
        for t, u in zip(toks, toks[1:]):
            if t.get("acc") and u["k"] in ("n", "i2"):
                t["acc"] = False; u["acc"] = True
        words.append("".join(t["r"] + ("ꜜ" if t.get("acc") else "") for t in toks))
    return " ".join(words)

out = {}
for name, rd in R.items():
    unsure = rd.endswith("?")
    rd = rd.rstrip("?")
    ro = romanize(rd)
    if unsure: ro = ro.replace("ꜜ", "")
    out[name] = {"ro": ro, "acc": (not unsure)}

if __name__ == "__main__":
    for k, v in out.items(): print(k, "→", v["ro"], "" if v["acc"] else "(無重音)")
    json.dump(out, open("romaji.json", "w", encoding="utf-8"), ensure_ascii=False)
