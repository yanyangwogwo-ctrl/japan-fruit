#!/usr/bin/env python3
"""Fetch the newest 12 monthly 明細データ files (野菜・果実) of 東京都中央卸売市場「市場統計情報」
and keep the 大田市場 fruit rows the site is built from.

  listing page  https://www.shijou.metro.tokyo.lg.jp/torihiki/geppo
  one file a month, named y<yyyymm>meisai_<date of that revision>, published around the middle of the next month.
  A file is sometimes re-issued with corrections under a new date, so the file names are what is compared.

Writes src/tokyo_fruit.csv (ym, market, chu, code, item, pref, dom, kg, yen) and src/tokyo_window.json.
Exit code 0 with "changed=false" when the 12 newest files are the ones already used (pass --force to rebuild anyway).
"""
import csv, datetime, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://www.shijou.metro.tokyo.lg.jp"
LISTING = BASE + "/torihiki/geppo"
FILES = BASE + "/documents/d/shijou/"
UA = "Mozilla/5.0 (compatible; japan-fruit-updater; +https://github.com/yanyangwogwo-ctrl/japan-fruit)"
MARKET = "大田市場"
EXTRA = {"ゆず"}   # a fruit the statistics file under 野菜
CSV_OUT = os.path.join(HERE, "src", "tokyo_fruit.csv")
WIN_OUT = os.path.join(HERE, "src", "tokyo_window.json")
# column index -> header text the code relies on
HEAD = {1: "年月(yyyymm)", 5: "市場", 7: "大分類", 9: "中分類", 10: "品目コード", 11: "品目名称",
        13: "産地", 14: "国内外区分", 15: "数量(kg)", 16: "金額(円)"}


def out(name, value):
    print(f"{name}={value}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"{name}={value}\n")


def download(url, path, tries=3):
    err = ""
    for k in range(tries):
        r = subprocess.run(["curl", "-sS", "-L", "--fail", "-m", "180", "-A", UA, "-o", path, url],
                           capture_output=True, text=True)
        if r.returncode == 0 and os.path.getsize(path) > 0:
            return
        err = r.stderr.strip()[:200]
        time.sleep(5 * (k + 1))
    sys.exit(f"download failed: {url}: {err}")


def label(months):
    (y0, m0), (y1, m1) = (int(months[0][:4]), int(months[0][4:])), (int(months[-1][:4]), int(months[-1][4:]))
    return str(y0) if (y0 == y1 and m0 == 1 and m1 == 12) else f"{y0}年{m0}月–{y1}年{m1}月"


def main():
    force = "--force" in sys.argv
    old = json.load(open(WIN_OUT, encoding="utf-8")) if os.path.exists(WIN_OUT) else {}
    tmp = tempfile.mkdtemp()

    download(LISTING, os.path.join(tmp, "listing.html"))
    page = open(os.path.join(tmp, "listing.html"), encoding="utf-8", errors="replace").read()
    found = {}
    for name, ym in re.findall(r"/documents/d/shijou/(y(\d{6})meisai[^\"'<>\s]*)", page):
        if name > found.get(ym, ""):
            found[ym] = name
    months = sorted(found)[-12:]
    idx = [int(m[:4]) * 12 + int(m[4:]) for m in months]
    if len(months) != 12 or any(b - a != 1 for a, b in zip(idx, idx[1:])):
        sys.exit(f"expected 12 consecutive monthly files, found {months}")
    today = datetime.date.today()
    if idx[-1] > today.year * 12 + today.month:
        sys.exit(f"newest file {months[-1]} is in the future")
    files = {m: found[m] for m in months}
    print("window", months[0], "-", months[-1], "| newest file", files[months[-1]])

    if files == old.get("files") and not force:
        print("no new or re-issued monthly file since the last update")
        out("changed", "false")
        return

    import openpyxl
    rows, per_month = [], {}
    for ym in months:
        path = os.path.join(tmp, ym + ".xlsx")
        download(FILES + files[ym], path)
        ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
        n = kg = 0
        for i, r in enumerate(ws.iter_rows(values_only=True)):
            if i == 0:
                bad = {k: r[k] for k, v in HEAD.items() if len(r) <= k or str(r[k]).strip() != v}
                if bad:
                    sys.exit(f"{files[ym]}: unexpected column headers {bad}")
                continue
            if r[5] != MARKET or not ((r[7] and "果" in str(r[7])) or r[11] in EXTRA):
                continue
            if str(r[1]) != ym:
                sys.exit(f"{files[ym]}: row for {r[1]} in the {ym} file")
            rows.append([r[1], r[5], r[9], r[10], r[11], r[13], r[14], r[15], r[16]])
            n += 1
            if r[14] == "国内":
                kg += r[15] or 0
        per_month[ym] = (n, kg)
        print(f"  {ym} {files[ym]}: {n} rows, 国内 {kg / 1000:,.0f} t")
        if n < 150 or kg < 3_000_000:
            sys.exit(f"{files[ym]}: too little 大田市場 fruit data ({n} rows, {kg} kg)")

    total_t = round(sum(kg for _, kg in per_month.values()) / 1000, 1)
    prev_t = old.get("domestic_t")
    if prev_t and not 0.75 <= total_t / prev_t <= 1.25:
        sys.exit(f"12-month domestic total {total_t:,.0f} t is too far from the previous {prev_t:,.0f} t")

    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ym", "market", "chu", "code", "item", "pref", "dom", "kg", "yen"])
        w.writerows(rows)
    same = files == old.get("files")   # a forced rebuild of the same files keeps the record of the last real update
    win = {"months": months, "files": files, "label": label(months), "domestic_t": total_t,
           "fetched": old.get("fetched") if same else today.isoformat(),
           "previous_months": old.get("previous_months") if same else old.get("months")}
    json.dump(win, open(WIN_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(rows), "rows |", win["label"], "|", f"{total_t:,.0f} t domestic")
    out("changed", "true")
    out("label", win["label"])


if __name__ == "__main__":
    main()
