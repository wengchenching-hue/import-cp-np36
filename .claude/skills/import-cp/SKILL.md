---
name: import-cp
description: 更新 TPBL 洋將 NP36 數據並產出續約建議。當使用者要求「更新數據」「重跑分析」「某隊的洋將續約建議」「某位洋將值不值得續約」「比較兩位洋將」,或季中、季末要重新評估時使用。
---

# import-cp:洋將續約評估

先判斷要做哪一項。A 才需要連網;B、C 直接用現有的 `reports/` 數據,並告知數據截止日(`reports/results.json` 的「最後比賽日」)。

## A. 更新數據
1. **擷取**(在背景執行,新球員多時要好幾分鐘):
   ```powershell
   python src/fetch.py --refresh
   ```
   遇到 429 程式會自己等;失敗就重跑,已抓的不會重抓。收到 403 就停下來回報,不要換身份或繞過。
2. **名稱對應**:
   ```powershell
   python src/build.py
   ```
   看印出的「疑似同一人」。姓名與生日都相同才加進 `src/build.py` 的 `ALIAS`,只有生日相同不合併。有新增要告訴使用者。
3. **分析與出圖**(依序):
   ```powershell
   python src/metric.py
   python src/analyze.py
   python src/figures.py
   python src/web.py
   ```
4. **查證**:用瀏覽器逐一開 `https://tpbl.basketball/players/<id>`,等 5 秒,執行下面這段讀「歷年數據」表。ID:53、17231、106、10869、34、43、10872、13、10、87。
   ```js
   [...document.querySelectorAll('table')[1].querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()).join(',')).join(';')
   ```
   每人一行 `<id>|<結果>`,存成 `data/raw/page_check_<YYYY-MM-DD>.txt`,再執行:
   ```powershell
   python src/verify_pages.py
   ```
   出現「不符」就先查原因,**不要繼續寫建議**。只差最後一場是個人頁較慢更新,屬正常。
5. **更新文件**:`續約建議_一頁.md`、`指標設計文件.md`、`PRD.md` 第 4 節的數字是手寫的,依 `results.json`、`renewal.csv`、`validity_players.csv`、`yoy.csv` 改,截止日一起改。結論若改變(例如預測力變顯著),要重寫該段文字,不能只換數字。
   `docs/簡報講稿.md` 與 `docs/簡報.pdf` 也是固定數字,不會自動更新;過期就告訴使用者。
6. **線上網站**:使用者要求時才更新。先提交 `site/`,再執行 `git subtree push --prefix site origin gh-pages`。
7. 回報:新增幾場、哪些洋將換了等級、查證結果。

## B. 單隊續約建議
1. 沒指定球隊,或要看全部:直接給 `reports/續約建議_各隊整合.md`(`figures.py` 自動產生),不必另寫。指定一隊才做以下步驟。
2. 從 `reports/renewal.csv` 取該隊。欄位:`est`(估計)、`lo`/`hi`(95% 區間)、`p_beat_new`(勝過換人的機率)、`tier`(分級)、`sensitive`(換前季權重會改變等級)、`np36`/`prev_np36`(本季/前季原始值)、`registered`(仍在名單上)。
3. 寫成 `reports/續約建議_<球隊>.md`,一頁以內,依序為:
   - 一句話結論,含把握程度
   - 每位洋將一列:分級、估計與區間、勝過換人的機率、一句理由(可用 TS%、失誤率、與前季的差距)
   - 簽約前要查的事(`sensitive` 或本季明顯下滑的人)
   - 這份建議不知道的事:防守、薪資、傷勢、搭配
4. `registered` 為 False 的人註明已不在名單。

## C. 單一球員或兩人比較
- 用 `renewal.csv`(本季洋將)或 `player_seasons.csv`(所有球員與球季),報估計值與區間。
- 比較兩人:差距的標準差約為 √(sd₁² + sd₂²),sd = (hi − lo) ÷ 3.92。差距小於 1.96 倍就說「分不出高下」,不要只看名次。

## 規則
- 數字一律來自程式輸出,不憑印象填。
- 「樣本不足」的人不給建議,就算數字很高。
- 不說「上季好所以下季會好」:洋將的跨季預測力目前無法證明。
- 含逐人數據的檔案只留在本機;要公開前先問使用者(TPBL 服務條款)。
