---
name: update-report
description: 重跑「沒有觀眾，主場優勢還在嗎？」專題並更新所有報告：重新下載或分析資料、重建專題網站、總結網頁與 PDF、橫式簡報 PDF，再檢查數字、用字與限制在網頁、一頁摘要、簡報、逐字稿四個版本是否一致，最後推上 GitHub。使用者說「重跑」「更新數字」「更新報告」「改了 periods.csv」「改了簡報或逐字稿」「檢查報告一不一致」「推上 GitHub」時使用，即使沒有明講 skill。
---

# 更新主場優勢報告

這個 Skill 把「改了資料或文字之後，讓所有產出重新對齊」的流程固定下來。需求以 `PRD.md` 為準，工作規則見 `CLAUDE.md`。全程用繁體中文回報。

## 步驟

先設定 `$env:PYTHONIOENCODING = "utf-8"`（或 Bash 的 `export PYTHONIOENCODING=utf-8`），所有指令在專案根目錄執行。

### 1. 判斷要從哪一步開始

| 改了什麼 | 從哪一步開始 |
|---|---|
| 要更新到最新球季、刪了 `data/raw` 的快取 | 2 |
| `config/periods.csv`（日期或時期） | 3 |
| `scripts/page_template.html`、`summary.md` 的文字 | 5 |
| `slides/project/` 的簡報、逐字稿 | 6 |

不確定就從 2 開始；有快取時重跑很快。

### 2. 下載

```powershell
python scripts/download.py
```

### 3. 分析、抽查、迴歸

```powershell
python scripts/analyze.py
python scripts/verify_sample.py
python scripts/regression.py
```

- Hook（`scripts/check_counts.py`）會在每個指令後自動檢查筆數。**Hook 失敗就停下來**，找出哪個聯賽季場數不對，不要繞過。
- `verify_sample.py` 比分不一致的場次要逐一列給使用者看。

### 4. 數字變了的話，更新手寫的文字

用 `git diff output/home_advantage_table.csv output/regression.csv` 看哪些數字變了。網頁的數字會自動更新，但下面這些是手寫的，要人工改：

- `output/summary.md`
- `slides/project/slides/*.html`（drop、leagues、cards 三頁的數字與講者備註）
- `output/口頭報告逐字稿.md`（數字是國字唸法，例如「零點三四」）

### 5. 重建網頁與 PDF

```powershell
python scripts/build_page.py
python scripts/make_pdf.py
python scripts/make_slides_pdf.py
python scripts/build_site.py
python scripts/make_handin.py
```

`make_handin.py` 會把三份文件印成 `output/作業上傳/` 的 PDF（交作業用）。`build_site.py` 會重建 `site/` 的 11 頁網站（GitHub Pages 首頁），並更新互動分析頁用的 `site/data/matches.json`。完成後確認頁數：`summary.pdf` 必須是 **1 頁**，`summary_A4_color.pdf` 3 頁，`簡報_橫式.pdf` 6 頁。一頁版超過 1 頁時，縮短文字，不要縮小字體。

### 6. 一致性檢查

```powershell
python scripts/check_consistency.py
python scripts/check_counts.py
```

`check_consistency.py` 檢查三件事，不通過就修到通過：

1. 簡報與一頁摘要的關鍵數字，和結果 CSV 一致。
2. 網站與四個報告版本都沒有禁用說法，例如「很可能」「會讓裁判」「黃牌尚未核對」。用字原則：裁判受觀眾影響只能說「可能」，並註明是推論。
3. 四個版本都列出四項限制：因果、樣本、定義、查證。

### 7. 線上簡報

如果 `slides/project/` 有改，線上簡報也要更新。用 claude-artifacts 的 `list_files` 確認線上檔案，再用 `publish_files`（mode `patch`）發佈改過的檔案。簡報 slug 為 `3905a925-4821-4276-aa5e-ef70a51d03ab`。

### 8. 推上 GitHub

提交前先給使用者看 `git status` 和改了什麼；使用者同意後才提交並推送：

```powershell
git add -A
git commit -m "更新報告：<改了什麼>"
git -c credential.helper= -c "credential.helper=!gh auth git-credential" push
```

GitHub Pages 會在一兩分鐘內自動更新總結網頁。

## 不能做的事

- 不能代填 `config/periods.csv` 的 `human_checked` 欄。這欄證明使用者本人查過，只能由使用者提供名字後照填。
- 不能手改 `output/*.csv` 或網頁裡的數字；要改就改資料或程式再重跑。
- 不能為了讓檢查通過而刪掉限制、放寬禁用說法清單，或關掉 Hook。

## 回報格式

最後用一張表告訴使用者：改了哪些檔案、哪些數字變了（舊值 → 新值）、三個 PDF 的頁數、兩個檢查是否通過，以及還需要使用者親自做的事。
