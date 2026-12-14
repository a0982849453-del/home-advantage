# 02 沒有觀眾，主場優勢還在嗎？

資料來源：[football-data.co.uk](https://www.football-data.co.uk/)（五大聯賽，2017/18–2023/24）

## 🌐 專題網站

| 網頁 | 連結 |
|---|---|
| 首頁 | [a0982849453-del.github.io/home-advantage](https://a0982849453-del.github.io/home-advantage/) |
| 互動分析（打字問、勾選條件或上傳 CSV） | [site/analyze.html](https://a0982849453-del.github.io/home-advantage/site/analyze.html) |
| 專案文件平台（PRD、CLAUDE.md、Skill） | [site/docs.html](https://a0982849453-del.github.io/home-advantage/site/docs.html) |

網站共 11 頁：首頁、互動分析、分期結果、控制球隊強弱、資料與定義、查證紀錄、下載與重跑、專案文件（總覽＋三份文件網頁版），由 `scripts/build_site.py` 從結果檔自動產生。互動分析頁可以直接輸入一句話（例如「利物浦 主場勝率」），或自選聯賽、球季、球隊、指標、日期區間，或上傳 football-data.co.uk 的 CSV，在瀏覽器裡當場算出主場優勢、95% 信賴區間與差異。

## 先讀這幾份

網站上的[「專案文件」平台](https://a0982849453-del.github.io/home-advantage/site/docs.html)把下面三份整理在一起。

1. [PRD.md](PRD.md)：需求規格書（研究問題、定義、需求與驗收標準、規格變更紀錄）
2. [CLAUDE.md](CLAUDE.md)：給 AI 代理的工作規則
3. [.claude/skills/update-report/SKILL.md](.claude/skills/update-report/SKILL.md)：Skill「更新報告」，在 Claude Code 說「重跑並更新報告」就會照這個流程做

## 執行順序

```powershell
python scripts/download.py       # 下載並合併 CSV（有快取：data/raw 已有的檔案不會重抓）
python scripts/analyze.py        # 依 config/periods.csv 分期，輸出表格與圖
python scripts/verify_sample.py  # 每個聯賽抽 10 場，與維基百科比對比分
python scripts/regression.py     # 延伸挑戰：控制球隊強弱的迴歸
python scripts/build_page.py     # 把結果做成一頁網頁 output/summary.html
python scripts/make_pdf.py       # 用 Edge 產生兩份 PDF：A4 一頁版、A4 彩色版
python scripts/make_slides_pdf.py  # 把 slides/project 的 6 頁簡報印成橫式 PDF
python scripts/build_site.py      # 產生專題網站 site/（11 頁，含互動分析與專案文件；GitHub Pages 首頁）
python scripts/make_handin.py     # 產生 output/作業上傳/ 的四個交作業檔
python scripts/check_consistency.py  # 檢查網頁、摘要、簡報、逐字稿的數字、用字、限制是否一致
python scripts/check_counts.py   # 筆數檢查（Hook 會自動執行）
```

## 檔案

| 檔案 | 內容 |
|---|---|
| `config/periods.csv` | 各聯賽疫情前、空場、部分觀眾、觀眾回歸的起訖日、出處連結；`human_checked` 欄位留給你逐一查證後填寫 |
| `output/home_advantage_table.csv` | 分期、分聯賽的指標表（n、主場勝率與 Wilson 95% CI、進球差、黃牌差、犯規差、射門差與 95% CI） |
| `output/fig_*.png` | 主場勝率、進球差、黃牌差、犯規差圖 |
| `output/verification_sample.csv` | 50 場抽查結果，附可點擊的維基百科連結 |
| `output/yellow_card_check.csv` | 空場期 5 場黃牌數與兩個獨立網站核對的結果 |
| `output/出處查證清單.html` | 逐列點開空場期出處並打勾的查證清單 |
| `output/regression.csv` | 控制球隊每季實力後的空場效果 |
| `output/summary.md` | 給球迷團體的一頁摘要 |
| `output/summary.html` | 同一份摘要的網頁版，圖表與數字由 `build_page.py` 從結果檔產生 |
| `output/summary.pdf` | A4 一頁版（白底黑字、精簡說明），適合列印或繳交 |
| `output/summary_A4_color.pdf` | A4 彩色版（和網頁一樣的配色與完整內容，3 頁） |
| `site/` | 專題網站（7 頁，數字與圖表全部由程式從結果檔產生；`site/data/matches.json` 是互動分析用的比賽資料） |
| `output/專題報告講稿.md` | 上台講稿（約 7 分鐘）：研究結果＋PRD、CLAUDE.md、Skill 介紹＋網站現場示範，附三分鐘版、備案、問答 |
| `output/作業上傳/` | 交作業用的四個檔案：`1_PRD.pdf`、`2_CLAUDE.md.pdf`、`3_Skill.pdf`、`4_網站連結.html`（由 `scripts/make_handin.py` 產生） |
| `site/docs.html`、`site/doc-*.html` | 專案文件平台：PRD、CLAUDE.md、Skill 的網頁版（由 `scripts/mdlite.py` 從原始 Markdown 轉換） |
| `scripts/analyze_tool.js` | 互動分析頁的計算程式（方法與 `analyze.py` 相同，已驗證 360 個數字一致） |
| `slides/project/` | 6 頁簡報的原始檔（每頁一個 HTML，含講者備註） |
| `output/簡報_橫式.pdf` | 上台報告用的 6 頁橫式簡報（16:9） |
| `output/口頭報告逐字稿.md` | 配合 6 頁簡報的逐字稿：完整版、三分鐘重點版、問答準備 |

## 還需要你親自做的事（AI 不能代勞）

1. **逐一點開 `config/periods.csv` 的出處連結**（可以用 `output/出處查證清單.html`，一列一個連結、可打勾），確認日期和頁面內容相符，再在 `human_checked` 欄填上你的名字和日期。AI 已在 2026-12-09 用網路搜尋核對過每一列，但出處要由你負責。
2. **黃牌抽查**：AI 已在 2026-12-09 從空場期每個聯賽各抽 1 場（共 5 場），用兩個獨立網站核對黃牌數，5 場都和多數來源一致，結果與連結在 `output/yellow_card_check.csv`。其中 2 場各網站之間說法不一，請你點連結看一下。犯規數仍沒有獨立來源核對。
3. 改了 `periods.csv` 之後，依序重跑 `analyze.py` 和 `regression.py`，再更新 `summary.md` 裡的數字。

## Hook（CH6）

`.claude/settings.json` 設定了 PostToolUse Hook：Claude Code 每跑完一個指令，就自動執行 `scripts/check_counts.py`，檢查以下三件事：

- 每個聯賽每一季的場數是否等於隊數 ×（隊數 − 1）（2019/20 法甲停賽，只有 279 場，例外處理）
- 資料中沒有重複的比賽
- 結果表中的 n 加總，是否等於分期後的資料筆數

不符時 exit 2，Claude 會收到錯誤訊息。在這個資料夾開啟 Claude Code，Hook 就會生效。
