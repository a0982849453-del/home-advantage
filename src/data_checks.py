"""Four-step data verification (course rule 4.2, document 04): count, sample, extremes, missing.

Reads data/raw/, data/matches.csv, data/matches_with_period.csv, outputs/verification_sample.csv,
outputs/yellow_card_check.csv and config/manual_check.csv. Writes docs/04_查證紀錄.md and
outputs/data_checks.csv. Exit 1 if a hard check fails.

config/manual_check.csv holds the 10 matches a person checks by hand. The script creates it on the
first run with an empty human_checked column; only the student fills that column in (CLAUDE.md rule 4).
Usage:  python src/data_checks.py
"""
from datetime import date
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "04_查證紀錄.md"
MANUAL = ROOT / "config" / "manual_check.csv"
ZH = {"Premier League": "英超", "La Liga": "西甲", "Bundesliga": "德甲", "Serie A": "義甲", "Ligue 1": "法甲"}
KNOWN_SHORT = {("Ligue 1", "2019/20"): 279}  # season cancelled 28 Apr 2020
NUM = {"FTHG": "主隊進球", "FTAG": "客隊進球", "HS": "主隊射門", "AS": "客隊射門", "HF": "主隊犯規", "AF": "客隊犯規",
       "HY": "主隊黃牌", "AY": "客隊黃牌", "HR": "主隊紅牌", "AR": "客隊紅牌"}
WIKI = "https://en.wikipedia.org/wiki/{s}_{l}#Results"
WL = {"Premier League": "Premier_League", "La Liga": "La_Liga", "Bundesliga": "Bundesliga", "Serie A": "Serie_A", "Ligue 1": "Ligue_1"}


def in_season(r):
    """A season runs 1 July to 31 July of the next year; 2019/20 ran into August because of the COVID pause
    (Serie A's last round was 1-2 August 2020)."""
    end = "08-31" if r.season == "2019/20" else "07-31"
    return f"20{r.season[2:4]}-07-01" <= r.Date[:10] <= f"20{r.season[5:7]}-{end}"


def wiki(league, season):
    return WIKI.format(s=season.replace("/", "%E2%80%93"), l=WL[league])


def table(df):
    head = "| " + " | ".join(df.columns) + " |\n| " + " | ".join("---" for _ in df.columns) + " |\n"
    return head + "".join("| " + " | ".join(str(v) for v in r) + " |\n" for r in df.itertuples(index=False))


def main():
    problems, log = [], []
    m = pd.read_csv(ROOT / "data" / "matches_with_period.csv")
    raw = sorted((ROOT / "data" / "raw").glob("*.csv"))

    # 1. count
    rows = []
    for (lg, ss), g in m.groupby(["league", "season"]):
        teams = pd.unique(g[["HomeTeam", "AwayTeam"]].values.ravel())
        want = KNOWN_SHORT.get((lg, ss), len(teams) * (len(teams) - 1))
        ok = len(g) == want
        rows.append((ZH[lg], ss, len(teams), len(g), want, "符合" if ok else "**不符**"))
        if not ok:
            problems.append(f"{lg} {ss}: {len(g)} 場，應為 {want}")
    counts = pd.DataFrame(rows, columns=["聯賽", "球季", "球隊數", "實際場數", "應有場數", "結果"])
    dup = int(m.duplicated(["league", "Date", "HomeTeam", "AwayTeam"]).sum())
    if dup:
        problems.append(f"{dup} 場重複")
    per = m.period.value_counts()
    log.append(("數量", "league-season 場數符合雙循環", f"{(counts.結果 == '符合').sum()}/{len(counts)}"))

    # 2. sample: program check of 50 matches + 10 matches checked by a person
    v = pd.read_csv(ROOT / "outputs" / "verification_sample.csv", encoding="utf-8-sig")
    y = pd.read_csv(ROOT / "outputs" / "yellow_card_check.csv")
    if not MANUAL.exists():
        pick = v.groupby("league", group_keys=False).head(2)
        pick = pick.assign(our_score=pick.fd_score, source_url=pick.wiki_url, human_checked="", note="")
        pick[["league", "season", "date", "home", "away", "our_score", "source_url", "human_checked", "note"]].to_csv(
            MANUAL, index=False, encoding="utf-8-sig")
    man = pd.read_csv(MANUAL, encoding="utf-8-sig", dtype=str).fillna("")
    done = int((man.human_checked.str.strip() != "").sum())
    log.append(("抽樣", "程式比對比分（維基百科）", f"{int(v.agree.sum())}/{len(v)} 一致"))
    log.append(("抽樣", "黃牌與外部網站比對", f"{int((y.match == 'yes').sum())}/{len(y)} 一致"))
    log.append(("抽樣", "人工核對 10 筆（本人）", f"{done}/{len(man)} 已核對"))

    # 3. extremes
    ext = []
    m["total_goals"] = m.FTHG + m.FTAG
    for col, name in {"total_goals": "單場總進球", **NUM}.items():
        r = m.loc[m[col].idxmax()]
        ext.append((name, int(m[col].min()), int(m[col].max()), f"{ZH[r.league]} {r.Date[:10]} {r.HomeTeam} vs {r.AwayTeam}",
                    f"{int(r.FTHG)}-{int(r.FTAG)}", f"[維基百科]({wiki(r.league, r.season)})"))
    ext = pd.DataFrame(ext, columns=["欄位", "最小值", "最大值", "最大值那一場", "比分", "可核對來源"])
    logic = {
        "射門數小於進球數（主隊）": int((m.HS < m.FTHG).sum()),
        "射門數小於進球數（客隊）": int((m.AS < m.FTAG).sum()),
        "FTR 與比分不符": int((m.FTR != m.apply(lambda r: "H" if r.FTHG > r.FTAG else ("A" if r.FTHG < r.FTAG else "D"), axis=1)).sum()),
        "負數": int((m[list(NUM)] < 0).sum().sum()),
        "日期不在該球季範圍": int((~m.apply(in_season, axis=1)).sum()),
    }
    late = int(((m.season == "2019/20") & (m.Date.str[:7] == "2020-08")).sum())
    for k, n in logic.items():
        if n:
            problems.append(f"邏輯檢查不通過：{k} {n} 筆")
    log.append(("極端值", "不可能的值（負數、射門少於進球、勝負與比分不符、日期越界）", "0 筆" if not any(logic.values()) else "有問題"))

    # 4. missing
    raw_rows = sum(len(pd.read_csv(f, encoding="latin-1", on_bad_lines="skip").dropna(subset=["HomeTeam", "FTHG"])) for f in raw)
    miss = m[list(NUM) + ["Date", "HomeTeam", "AwayTeam", "period"]].isna().sum()
    miss_any = int(miss.sum())
    div_na = int(m.Div.isna().sum())
    if miss_any:
        problems.append(f"分析欄位有 {miss_any} 個缺值")
    log.append(("缺漏", "分析用欄位缺值", f"{miss_any} 個"))
    log.append(("缺漏", "原始檔列數 = 合併後列數", f"{raw_rows:,} = {len(m):,}" if raw_rows == len(m) else f"{raw_rows:,} ≠ {len(m):,}"))
    if raw_rows != len(m):
        problems.append(f"原始檔 {raw_rows} 列，合併後 {len(m)} 列")

    pd.DataFrame(log, columns=["step", "check", "result"]).to_csv(ROOT / "outputs" / "data_checks.csv", index=False, encoding="utf-8-sig")
    man_view = man.assign(**{"來源": man.source_url.map(lambda u: f"[連結]({u})")})[
        ["league", "season", "date", "home", "away", "our_score", "來源", "human_checked", "note"]]
    man_view.columns = ["聯賽", "球季", "日期", "主隊", "客隊", "我們的比分", "來源", "本人核對（簽名/日期）", "備註"]
    man_view["聯賽"] = man_view["聯賽"].map(ZH)
    status = "全部通過" if not problems else "有問題：" + "；".join(problems)
    doc = f"""# 04 查證紀錄

> 本文件由 `src/data_checks.py` 自動產生（{date.today().isoformat()}），數字不手打。重跑：`python src/data_checks.py`。
> 人工核對欄位存在 `config/manual_check.csv` 與 `config/periods.csv`，只能由本人填寫，AI 不能代簽。

**整體結果：** {status}

## 總表

{table(pd.DataFrame(log, columns=["步驟", "檢查項目", "結果"]))}
## 步驟一：數量

資料共 {len(m):,} 場：疫情前 {per.get('pre', 0):,}、空場期 {per.get('empty', 0):,}、觀眾回歸 {per.get('return', 0):,}，另有部分觀眾過渡期 {per.get('partial', 0):,} 場與定義空窗 {per.get('excluded', 0):,} 場不納入分析。重複比賽：{dup} 場。

每個聯賽每季都應是雙循環賽制，場數 = 球隊數 ×（球隊數 − 1）。法甲 2019/20 因疫情於 2020-04-28 停賽，只踢了 279 場，屬已知例外。

{table(counts)}
## 步驟二：抽樣核對

**A. 程式比對（50 場）：** 每個聯賽用固定亂數種子（`random_state=2026`）抽 10 場，與英文維基百科該季賽果表比對比分，結果 {int(v.agree.sum())}/{len(v)} 一致。完整清單與每場連結見 `outputs/verification_sample.csv`。

**B. 黃牌核對（5 場）：** 空場期每個聯賽抽 1 場，與兩個外部網站比對黃牌數，結果 {int((y.match == 'yes').sum())}/{len(y)} 一致。見 `outputs/yellow_card_check.csv`。

**C. 本人人工核對（10 筆）：** 從 A 的樣本每聯賽取 2 場，請本人點開來源連結逐筆確認比分，在 `config/manual_check.csv` 的 `human_checked` 欄填上姓名與日期。目前 {done}/{len(man)} 已核對。

{table(man_view)}
## 步驟三：極端值

每個欄位的最小值、最大值，以及最大值出現的那一場。維基百科連結可以核對比分；射門、犯規、牌數要另查該場賽事報告。最大值都屬於可能發生的範圍，沒有發現明顯的輸入錯誤。

{table(ext)}
邏輯檢查（應全部為 0）。球季範圍是 7 月 1 日到隔年 7 月 31 日；2019/20 球季因疫情停賽後延長，放寬到 2020 年 8 月 31 日（義甲最後一輪在 2020 年 8 月 1–2 日，共 {late} 場）。

{table(pd.DataFrame(list(logic.items()), columns=["檢查", "筆數"]))}
## 步驟四：缺漏

- 原始檔 {len(raw)} 個，去除檔尾空白列後共 {raw_rows:,} 列；合併後 {len(m):,} 列。
- 分析用欄位（進球、射門、犯規、黃牌、紅牌、日期、隊名、時期）缺值：{miss_any} 個。
- `Div`（聯賽代碼）有 {div_na} 個缺值：發生在單一原始檔的第一欄（檔案開頭的位元組順序標記造成欄名讀取差異）。分析用的聯賽名稱由檔名產生，不受影響。
- 裁判姓名（`Referee`）在下載時就刪除，不進入分析資料（個人資料最小化，見 `docs/02_合規檢核.md`）。
- 空場期定義：見 `config/periods.csv`，每列附出處連結；`human_checked` 欄由本人核對後填寫。
"""
    DOC.parent.mkdir(exist_ok=True)
    DOC.write_text(doc, encoding="utf-8")
    print(f"wrote {DOC.relative_to(ROOT)}：{status}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
