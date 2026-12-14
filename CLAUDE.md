# CLAUDE.md：給 AI 代理的工作規則

本專案的需求以 [PRD.md](PRD.md) 為準。動手前先讀 PRD；需求有變，先改 PRD 的「規格變更紀錄」，再改程式和報告。

## Skill

重跑或更新報告時，照 `.claude/skills/update-report/SKILL.md` 的步驟做。

## 語言

- 一律用繁體中文回覆與撰寫報告；程式碼、檔名、指令除外。

## 執行順序

```powershell
python scripts/download.py
python scripts/analyze.py
python scripts/verify_sample.py
python scripts/regression.py
python scripts/build_page.py
python scripts/make_pdf.py
python scripts/make_slides_pdf.py
python scripts/build_site.py
python scripts/make_handin.py
python scripts/check_consistency.py
python scripts/check_counts.py
```

Windows 主控台印中文會出錯時，先設定 `$env:PYTHONIOENCODING = "utf-8"`。

## 規則

1. **數字不手打。** 網站（`build_site.py`）、一頁網頁與 PDF（`build_page.py`）的數字都從 `output/*.csv` 產生；要改數字就改資料或程式，再重跑。
2. **結果檔保留 6 位小數**（`float_format="%.6f"`），只在顯示時四捨五入。
3. **改了 `config/periods.csv`**，要依序重跑 `analyze.py`、`regression.py`、`build_page.py`、`make_pdf.py`，並更新 `summary.md`、簡報與逐字稿裡的數字。
4. **`human_checked` 欄只能由使用者本人填寫。** AI 可以整理連結、協助核對，但不能代簽。
5. **Hook 失敗（exit 2）就停下來**找出筆數不符的原因，不要繞過或關掉 Hook。
6. **用字不超出資料能證明的範圍。** 「裁判受觀眾影響」只能說「可能」，並註明是推論；不寫「證明」「造成」。
7. **四個版本說法一致：** 總結網頁（`scripts/page_template.html`）、`output/summary.md`、簡報（`slides/project/`）、`output/口頭報告逐字稿.md`；另有涵蓋四項成果與網站示範的 `output/專題報告講稿.md`。改一處，其他幾處一起改，再跑 `check_consistency.py`。
8. **限制必須列出**，至少四項：相關不等於因果、單一聯賽樣本小、空場定義影響結果、查證範圍有限。
9. 新增的查證或抽查，結果存成 CSV 並附可點擊的來源連結。
10. **改了 `analyze.py` 的算法**，`scripts/analyze_tool.js` 要跟著改，並在瀏覽器確認互動分析頁用內建資料算出的數字和 `output/home_advantage_table.csv` 一致。
