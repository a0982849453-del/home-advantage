# 02 沒有觀眾，主場優勢還在嗎？

**題號 02｜歐洲五大聯賽 2017/18–2023/24｜寫給球迷團體的運動情報專題**

資料來源：[football-data.co.uk](https://www.football-data.co.uk/)。比分查證用英文維基百科（CC BY-SA 4.0）。

| 網站 | 連結 |
|---|---|
| 首頁 | [a0982849453-del.github.io/home-advantage](https://a0982849453-del.github.io/home-advantage/) |
| 互動分析（打字問、勾選條件或上傳 CSV） | [site/analyze.html](https://a0982849453-del.github.io/home-advantage/site/analyze.html) |
| 專案文件平台（PRD、CLAUDE.md、Skill） | [site/docs.html](https://a0982849453-del.github.io/home-advantage/site/docs.html) |

---

## 一、從零開始重跑

### 環境需求

- **Python 3.12：** 測試版本見 `requirements.txt`。
- **Microsoft Edge：** 產生 PDF 用，Windows 內建。沒有 Edge 時，加上 `--no-pdf` 略過 PDF 步驟。
- **網路連線：** 第一次執行要下載 35 個資料檔和 25 個維基百科頁面。簡報 PDF 的字型也從 Google Fonts 載入。
- **不需要任何 API 金鑰：** 見 `.env.example`。

### 步驟

```powershell
git clone https://github.com/a0982849453-del/home-advantage.git
cd home-advantage
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/run_all.py
```

**一行指令跑完全部流程：** `python src/run_all.py`。不產生 PDF 時用 `python src/run_all.py --no-pdf`。

依序執行：下載與雜湊核對、分期分析、抽查比分、四步查證、迴歸、情報報告、簡報與講稿、一頁摘要與 PDF、網站、交作業檔，最後跑一致性檢查和筆數檢查。任何一步失敗都會停下來。

- **下載有快取：** 第二次執行不會重新下載。
- **固定隨機種子：** 唯一的隨機步驟是抽查樣本，固定用 `random_state=2026`（`src/verify_sample.py`），每次抽到同樣的 50 場。

### 預期輸出的關鍵數字

重跑後應該得到下面的數字。這些數字也在 `outputs/home_advantage_table.csv`、`outputs/regression.csv`；`src/check_consistency.py` 會檢查本節數字與結果檔一致。

| 項目 | 數字 |
|---|---|
| 下載後合併 | **12,607** 場（35 個聯賽×球季） |
| 納入分析 | **12,219** 場：疫情前 **4,961**、空場期 **1,940**、觀眾回歸 **5,318**；排除部分觀眾過渡期與定義空窗 |
| 主場勝率（五大聯賽合計） | 疫情前 **0.450** → 空場期 **0.399** → 觀眾回歸 **0.438** |
| 每場主客進球差 | **+0.34** → **+0.14** → **+0.31** |
| 每場黃牌主客差 | **−0.27** → **+0.01** → **−0.28** |
| 控制球隊強弱後的空場效果 | 進球差 **−0.20**、黃牌差 **+0.28** |
| 比分抽查 | **50/50** 與維基百科一致 |

---

## 二、專案結構

```
home-advantage/
├── README.md            ← 本檔：重跑步驟、環境需求、預期關鍵數字
├── requirements.txt     ← 套件清單（含測試版本）
├── .gitignore           ← 排除 .env、虛擬環境、原始資料
├── .env.example         ← 本專案不用金鑰；只說明變數放法
├── PRD.md               ← 需求規格書（需求、驗收標準、規格變更紀錄）
├── CLAUDE.md            ← 給 AI 代理的工作規則
├── SKILL.md             ← Skill「更新報告」的副本（實際生效的在 .claude/skills/update-report/）
├── 情報報告簡報.pdf     ← 8 分鐘發表用的 12 頁簡報（outputs/ 內同一份）
├── index.html           ← 網站入口：點開就跳到 site/index.html（直接開本機檔案也能用互動分析）
├── .claude/             ← Skill（update-report）與筆數檢查 Hook
├── config/              ← 空場期定義與出處（periods.csv）、人工核對清單（manual_check.csv）
├── src/                 ← 程式（run_all.py 一行重跑）
├── data/
│   ├── sample/          ← 50 場小型樣本（事實欄位）
│   ├── checksums.csv    ← 35 個原始檔的 SHA-256
│   └── README.md        ← 原始資料的下載方式與為什麼不附原始檔
├── outputs/             ← 圖表、結果表、摘要、簡報 PDF、講稿（都可由程式重新產生）
├── slides/              ← 簡報原始檔：project/（6 頁研究結果）、report/（12 頁情報報告）
├── site/                ← 專題網站（GitHub Pages）
└── docs/
    ├── 01_提案.md
    ├── 02_合規檢核.md
    ├── 03_資料字典.md
    ├── 04_查證紀錄.md   ← 由 src/data_checks.py 產生
    ├── 05_情報報告.md   ← 由 src/build_report.py 產生
    ├── 06_AI使用紀錄.md
    ├── 07_AI揭露書.md   ← 必須本人撰寫（目前只有格式）
    └── ai_logs/         ← Claude Code 對話匯出檔（已遮蔽個資）
```

## 三、主要產出

| 檔案 | 內容 |
|---|---|
| `docs/05_情報報告.md` | 情報報告：結論先行、建議、研究問題與答案、圖表、「本分析不能回答什麼」 |
| `outputs/情報報告簡報.pdf`、`outputs/情報報告簡報講稿.md` | 8 分鐘發表用的 12 頁簡報與講稿 |
| `outputs/簡報_橫式.pdf`、`outputs/口頭報告逐字稿.md` | 6 頁研究結果簡報與逐字稿 |
| `outputs/專題報告講稿.md` | 介紹 PRD、CLAUDE.md、Skill 與網站示範的講稿 |
| `outputs/summary.pdf`、`outputs/summary_A4_color.pdf`、`outputs/summary.md` | 給球迷團體的一頁摘要（A4 一頁版、彩色版、文字版） |
| `outputs/home_advantage_table.csv`、`outputs/regression.csv`、`outputs/fig_*.png` | 分期、分聯賽指標表（n 與 95% 信賴區間）、迴歸結果、圖 |
| `outputs/verification_sample.csv`、`outputs/yellow_card_check.csv`、`outputs/data_checks.csv` | 查證結果 |
| `outputs/出處查證清單.html` | 逐列點開空場期出處並打勾的清單 |
| `outputs/作業上傳/` | PRD、CLAUDE.md、Skill 的 PDF 與網站連結檔 |
| `site/` | 專題網站 11 頁（含互動分析與專案文件平台） |

## 四、還需要本人做的事（AI 不能代勞）

1. **核對空場期出處：** 逐一點開 `config/periods.csv` 的出處連結（可用 `outputs/出處查證清單.html`），確認後在 `human_checked` 欄填上姓名和日期。
2. **人工核對 10 場比分：** 點開 `config/manual_check.csv` 的 10 場來源連結，核對後填寫 `human_checked`。
3. **撰寫 `docs/07_AI揭露書.md`：** 必須本人撰寫。
4. **確認兩份文件：** 檢查 `docs/06_AI使用紀錄.md` 和 `docs/ai_logs/`，確認內容與遮蔽無誤。繳交前重新匯出最新對話。
5. **填寫負責人：** 在 `PRD.md` 填上負責人。
6. **繳交命名：** 規定是「學號_題號_簡稱」，路徑不要用中文或空白。例如用 `git archive --prefix=M1234567_02_home-advantage/ -o M1234567_02_home-advantage.zip HEAD` 打包，這樣只會包含 GitHub 上的檔案，不含原始資料。

## Hook（CH6）

`.claude/settings.json` 設定了 PostToolUse Hook：Claude Code 每跑完一個指令，就自動執行 `src/check_counts.py`，檢查三件事：
- 每個聯賽每季的場數是否等於隊數 ×（隊數 − 1）。2019/20 法甲停賽，只有 279 場，例外處理。
- 有沒有重複的比賽。
- 結果表的 n 加總是否等於分期後的筆數。

不符時以 exit 2 結束，Claude 會收到錯誤訊息。
