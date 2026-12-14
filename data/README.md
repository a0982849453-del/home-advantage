# data/：資料說明

## 原始資料怎麼取得

| 資料 | 來源 | 取得方式 | 存放位置 |
|---|---|---|---|
| 五大聯賽 2017/18–2023/24 賽果與比賽統計（35 個 CSV） | [football-data.co.uk](https://www.football-data.co.uk/)，網址格式 `https://www.football-data.co.uk/mmz4281/{球季}/{聯賽代碼}.csv`（E0 英超、SP1 西甲、D1 德甲、I1 義甲、F1 法甲） | `python src/download.py` | `data/raw/` |
| 抽查比分用的維基百科賽季頁原始碼（25 頁） | 英文維基百科（CC BY-SA 4.0） | `python src/verify_sample.py`（只下載抽到的賽季） | `data/wiki/` |

兩者都由 `src/fetch.py` 下載，做到四件事：
- **快取：** 已存在的檔案不重複下載，要更新就刪掉該檔。
- **節流：** 兩次請求至少間隔 2 秒。
- **重試：** 網路錯誤、429、5xx 時最多試 3 次，等待時間逐次加倍。
- **紀錄：** 每次請求都寫進 `data/fetch_log.csv`，包括時間、網址、狀態碼、大小、SHA-256。

## 為什麼原始檔不放進繳交檔

- football-data.co.uk 網站上沒有寫明可以重新散布資料（見 `docs/02_合規檢核.md`），所以 `data/raw/` 和由它合併出來的 `data/matches.csv`、`data/matches_with_period.csv` 都列在 `.gitignore`，不放進繳交檔。
- 維基百科頁面雖然可以依 CC BY-SA 散布，但屬於快取，一樣不附，執行程式時會重新下載。

## 怎麼確認下載到的是同一份資料

- **雜湊值清單：** `data/checksums.csv` 記錄了我們分析時用的 35 個原始檔，內容包括檔名、網址、大小、SHA-256。
- **自動比對：** `src/download.py` 每次執行都會自動比對；有檔案不同時會印出警告。
- **可能的原因：** football-data.co.uk 偶爾會更正舊資料，遇到警告請先跑 `python src/check_counts.py` 和 `python src/data_checks.py`，看筆數和查證是否仍然通過。

## data/sample/：小型樣本

`data/sample/matches_sample.csv` 是抽查用的 50 場比賽，每聯賽 10 場，由 `src/verify_sample.py` 用固定種子 `random_state=2026` 抽出。

- **只放事實欄位：** 比分、射門、犯規、黃紅牌、日期、隊名、時期。
- **不含任何內容：** 不含賠率，也不含裁判姓名。
- **可以核對：** 每一場都能在 `outputs/verification_sample.csv` 找到對應的維基百科連結。

欄位說明見 `docs/03_資料字典.md`。

## 其他檔案

| 檔案 | 說明 | 是否繳交 |
|---|---|---|
| `checksums.csv` | 原始檔 SHA-256 | 是 |
| `sample/matches_sample.csv` | 50 場樣本 | 是 |
| `fetch_log.csv` | 下載紀錄（每台電腦不同） | 否 |
| `raw/`、`wiki/`、`matches.csv`、`matches_with_period.csv` | 原始資料與合併檔，執行程式就會產生 | 否 |

## 資料來源致謝

- 賽果資料：Football-Data.co.uk。
- 比分查證：Wikipedia contributors，CC BY-SA 4.0。
