# 洋將 CP 值:台灣職籃外籍球員評估指標

> [!IMPORTANT]
> **教育使用聲明:本專案為課堂 AI 作業,僅供教育用途,不得下載、散布或作商業使用。**
> 內容由學生使用 AI 工具(Claude)協助製作,非 TPBL 或 P. LEAGUE+ 官方資料。完整說明見 [LICENSE](LICENSE)。

用「每 36 分鐘淨得分貢獻」(NP36)評估 TPBL 洋將,協助判斷是否續約。

> **GitHub 版本不含逐人數據。** 受官網服務條款限制,`data/`、`web/data.js`、球員排行、七隊整合表與逐人 CSV 沒有上傳。在本機依「重跑」的順序執行即可產生;重跑前請先讀 [合規檢核](docs/合規檢核.md)。

## 查詢網站
- **線上公開版**:[https://wengchenching-hue.github.io/import-cp-np36/](https://wengchenching-hue.github.io/import-cp-np36/)(只含 NP36 評分、區間、續約建議與上場分鐘)
- **直接查詢**:雙擊 `web/index.html`,不需安裝或連網。
- **更新數據後再開**:雙擊 `更新並開啟網站.bat`(需要 Python 與網路)。

可依球隊看續約建議、搜尋與排序所有球員、比較兩人、看逐場紀錄。命中率、得分、正負值與逐場紀錄只在本機版 `web/` 提供,**請勿公開上傳**。

## 文件
| 想看什麼 | 檔案 |
|---|---|
| 簡報(11 頁 PDF) | [docs/簡報.pdf](docs/簡報.pdf) |
| 講稿與問答準備 | [docs/簡報講稿.md](docs/簡報講稿.md) |
| 給總管的一頁續約建議 | [reports/續約建議_一頁.md](reports/續約建議_一頁.md) |
| **七隊洋將續約建議(整合版)** | [線上網站「續約建議」](https://wengchenching-hue.github.io/import-cp-np36/),本機檔 `reports/續約建議_各隊整合.md` |
| 指標設計、效度、預測力、限制 | [docs/指標設計文件.md](docs/指標設計文件.md) |
| 球員排行與信賴區間 | [線上網站「球員查詢」](https://wengchenching-hue.github.io/import-cp-np36/),本機檔 `reports/球員排行.md` |
| 專案規劃書 | [docs/PRD.md](docs/PRD.md) |
| 合規檢核 | [docs/合規檢核.md](docs/合規檢核.md) |

![續約森林圖](reports/fig_renewal.png)
![效度與跨季穩定性](reports/fig_validity.png)

## 重跑
需要 pandas、numpy、scipy、matplotlib。
```
python src/metric.py            # 指標自我檢查
python src/fetch.py --refresh   # 更新本季資料(只補抓新比賽)
python src/analyze.py           # 整理資料 + 全部分析
python src/verify_pages.py      # 10 位球員與個人頁比對(讀最新一份個人頁快照)
python src/figures.py           # 圖、排行、各隊整合建議
python src/web.py               # 匯出 web/data.js(本機版)與 site/(公開版)
git subtree push --prefix site origin gh-pages   # 提交 site/ 後,更新線上公開版
```
`data/`、`web/data.js` 受官網條款限制,請勿公開上傳。文件中的數字是 2026-12-20 的結果,重跑後要手動更新;完整流程見 [專案 Skill](.claude/skills/import-cp/SKILL.md)。
