# CLAUDE.md：給 AI 代理的工作規則

本專案的需求以 [PRD.md](PRD.md) 為準。動手前先讀 PRD；需求有變，先改 PRD 的「規格變更紀錄」，再改程式和報告。

## Skill

重跑或更新報告時，照 `.claude/skills/update-report/SKILL.md` 的步驟做。

## 語言

- 一律用繁體中文回覆與撰寫報告；程式碼、檔名、指令除外。

## 執行順序

一行跑完全部流程：`python src/run_all.py`（沒有 Edge 時加 `--no-pdf`）。它依序執行：

```powershell
python src/download.py
python src/analyze.py
python src/verify_sample.py
python src/data_checks.py
python src/regression.py
python src/build_report.py
python src/build_report_slides.py
python src/build_page.py
python src/make_pdf.py
python src/make_slides_pdf.py
python src/make_slides_pdf.py report
python src/build_site.py
python src/make_handin.py
python src/check_consistency.py
python src/check_counts.py
```

Windows 主控台印中文會出錯時，先設定 `$env:PYTHONIOENCODING = "utf-8"`。

## 規則

1. **數字不手打。** 網站（`build_site.py`）、一頁網頁與 PDF（`build_page.py`）的數字都從 `outputs/*.csv` 產生；要改數字就改資料或程式，再重跑。
2. **結果檔保留 6 位小數**（`float_format="%.6f"`），只在顯示時四捨五入。
3. **改了 `config/periods.csv`**，要依序重跑 `analyze.py`、`regression.py`、`build_page.py`、`make_pdf.py`，並更新 `summary.md`、簡報與逐字稿裡的數字。
4. **`human_checked` 欄只能由使用者本人填寫。** AI 可以整理連結、協助核對，但不能代簽。
5. **Hook 失敗（exit 2）就停下來**找出筆數不符的原因，不要繞過或關掉 Hook。
6. **用字不超出資料能證明的範圍。** 「裁判受觀眾影響」只能說「可能」，並註明是推論；不寫「證明」「造成」。
7. **四個版本說法一致：** 總結網頁（`src/page_template.html`）、`outputs/summary.md`、簡報（`slides/project/`）、`outputs/口頭報告逐字稿.md`；另有涵蓋四項成果與網站示範的 `outputs/專題報告講稿.md`。改一處，其他幾處一起改，再跑 `check_consistency.py`。
8. **限制必須列出**，至少四項：相關不等於因果、單一聯賽樣本小、空場定義影響結果、查證範圍有限。
9. 新增的查證或抽查，結果存成 CSV 並附可點擊的來源連結。
10. **改了 `analyze.py` 的算法**，`src/analyze_tool.js` 要跟著改，並在瀏覽器確認互動分析頁用內建資料算出的數字和 `outputs/home_advantage_table.csv` 一致。
11. **擷取守規矩。** 所有網路下載都經過 `src/fetch.py`（快取、節流、重試、紀錄）；動手前先讀目標網站的 robots.txt，只用允許的路徑；不繞過登入、付費牆、驗證碼。
12. **原始資料不推上 GitHub。** 來源沒有明確的重新散布授權，`data/raw/` 等列在 `.gitignore`；只提交 `data/checksums.csv` 與 `data/sample/`。不收集個人資料（裁判姓名已刪除）。
13. **`docs/07_AI揭露書.md` 只能由使用者本人撰寫**；`docs/04`、`docs/05`、`slides/report/` 與 `outputs/情報報告簡報講稿.md` 由程式產生，不要手改。
