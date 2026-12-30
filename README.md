# 從批發數據找日本當造水果

日本水果當造期一覽。

網站：https://yanyangwogwo-ctrl.github.io/japan-fruit/

## 數據

- 產期主體：東京都中央卸売市場「市場統計情報」明細データ，大田市場、國產果實，最新 12 個月（每個曆月取最新一個）。
- 旬嘅細分同部分品種行：東京青果「産地カレンダー」。
- 對比同補充：農林水產省青果物卸売市場調査、名古屋、大阪府、福岡、徳島各市場年報（2025）、農水省特産果樹生産動態等調査（2023 年產）、財務省貿易統計（出口香港，2025）。

## 更新

`.github/workflows/update.yml` 每月 20 至 25 號（香港時間 11:17）執行：

1. `build/fetch_tokyo.py` 由東京都中央卸売市場網站下載最新 12 個月嘅月檔，抽出大田市場果實數據。冇新月檔就停。
2. `build/build_all.sh` 重建 `index.html` 同 `cmp.json`。
3. `build/check.py` 檢查覆蓋率同變動幅度；唔合格就唔發佈。合格就寫 `build/last_update.json` 並發佈。

本機重建：`sh build/build_all.sh && python build/check.py`（需要 Python 3、Node.js；下載數據另需 `openpyxl`）。
