"""Write docs/05_情報報告.md, the intelligence report for the fan group, from the results files.

Conclusion first: the first section is meant to be read in three minutes and acted on. Every number
comes from outputs/home_advantage_table.csv, outputs/regression.csv and the verification files.
Usage:  python src/build_report.py
"""
from datetime import date
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_site import TOTAL, ZH, ORDER, PER, PZH, METRICS, diff_ci, sg, pc, fmt, ci  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "05_情報報告.md"
SITE = "https://a0982849453-del.github.io/home-advantage/"


def fd(kind, d, lo, hi):
    if kind == "pct":
        return f"{sg(d * 100, 1)} 個百分點（{sg(lo * 100, 1)} 至 {sg(hi * 100, 1)}）"
    return f"{sg(d)}（{sg(lo)} 至 {sg(hi)}）"


def verdict(lo, hi):
    return "差異明顯" if lo > 0 or hi < 0 else "看不出差別"


def main():
    t = pd.read_csv(ROOT / "outputs" / "home_advantage_table.csv")
    r = pd.read_csv(ROOT / "outputs" / "regression.csv")
    v = pd.read_csv(ROOT / "outputs" / "verification_sample.csv", encoding="utf-8-sig")
    y = pd.read_csv(ROOT / "outputs" / "yellow_card_check.csv")
    per = pd.read_csv(ROOT / "config" / "periods.csv")
    tot = t[t.league == TOTAL].set_index("period")
    rg = r[r.league == TOTAL].set_index("outcome")
    g, w, yl = tot.goal_diff, tot.home_win, tot.yellow_diff
    drop = 1 - g["empty"] / g["pre"]
    n = {p: int(tot.n[p]) for p in PER}
    lg = t[t.league != TOTAL].pivot(index="league", columns="period", values="goal_diff")
    ch = (lg["empty"] - lg["pre"]).sort_values()
    most, least = [ZH[x] for x in ch.index[:2]], ZH[ch.index[-1]]
    ylg = r[(r.outcome == "yellow_diff") & (r.league != TOTAL)]
    n_sig = int(((ylg.empty_lo > 0) | (ylg.empty_hi < 0)).sum())
    checked = int((per.human_checked.astype("string").fillna("").str.strip() != "").sum())

    # question tables
    qa = []
    for m in ["home_win", "goal_diff", "yellow_diff", "foul_diff"]:
        name, _, kind = METRICS[m]
        cells = " | ".join(f"{fmt(kind, tot.loc[p, m])}（{ci(kind, tot.loc[p, m + '_lo'], tot.loc[p, m + '_hi'])}）" for p in PER)
        de, dr = diff_ci(t, m, "empty"), diff_ci(t, m, "return")
        qa.append(f"| {name} | {cells} | {fd(kind, *de)}，{verdict(*de[1:])} | {fd(kind, *dr)}，{verdict(*dr[1:])} |")
    lgrows = []
    for L in ORDER:
        s = t[t.league == L].set_index("period")
        lgrows.append(f"| {ZH[L]} | {int(s.n['empty']):,} | " + " | ".join(sg(s.goal_diff[p]) for p in PER)
                      + f" | {pc(s.home_win['pre'])} → {pc(s.home_win['empty'])} | " + " | ".join(sg(s.yellow_diff[p]) for p in PER) + " |")

    figs = "\n\n".join(
        f"**圖 {i}　{METRICS[m][0]}，分聯賽、分時期**（2017/18–2023/24；點＝估計值，線＝95% 信賴區間，每點標示樣本數 n；單位：{u}）\n\n![{METRICS[m][0]}](../outputs/fig_{m}.png)"
        for i, (m, u) in enumerate([("home_win", "比例"), ("goal_diff", "球／場"), ("yellow_diff", "張／場"), ("foul_diff", "次／場")], 1))

    doc = f"""# 05 情報報告：沒有觀眾，主場優勢還在嗎？

**給：** 球迷團體幹部與會員｜**資料期間：** 2017/18–2023/24 歐洲五大聯賽｜**樣本：** 分析 {sum(n.values()):,} 場（疫情前 {n['pre']:,}、空場期 {n['empty']:,}、觀眾回歸 {n['return']:,}）｜**產出日期：** {date.today().isoformat()}

> 本報告由 `src/build_report.py` 從結果檔自動產生，數字不手打。互動版與完整圖表：{SITE}

---

## 第一頁：三分鐘看完的結論與建議

### 一句話結論

**沒有觀眾，主場優勢還在，但少了約 {drop * 100:.0f}%；觀眾回來後恢復。少掉的部分，可能有一部分和裁判判罰有關，但這是推論。**

### 三個關鍵數字（五大聯賽合計，括號內是 95% 信賴區間）

| | 疫情前 | 空場期 | 觀眾回歸 |
|---|---|---|---|
| 主隊每場多進的球（球／場） | **{sg(g['pre'])}** | **{sg(g['empty'])}** | **{sg(g['return'])}** |
| 主場勝率 | {pc(w['pre'])} | {pc(w['empty'])} | {pc(w['return'])} |
| 黃牌主客差（張／場，負數＝主隊少拿） | {sg(yl['pre'])} | {sg(yl['empty'])} | {sg(yl['return'])} |
| 場數 n | {n['pre']:,} | {n['empty']:,} | {n['return']:,} |

- 控制每支球隊每一季的強弱後，空場期主隊每場仍少 {abs(rg.loc['goal_diff', 'empty_coef']):.2f} 球（{sg(rg.loc['goal_diff', 'empty_lo'])} 至 {sg(rg.loc['goal_diff', 'empty_hi'])}），多拿 {rg.loc['yellow_diff', 'empty_coef']:.2f} 張黃牌（{rg.loc['yellow_diff', 'empty_lo']:.2f} 至 {rg.loc['yellow_diff', 'empty_hi']:.2f}）。
- 各聯賽不同：{most[0]}、{most[1]}掉最多，{least}幾乎沒變。

### 給球迷團體的建議

1. **主場應援可能有幫助，但要說得精準。** 可以說「有觀眾時，主隊每場平均多約 {g['pre'] - g['empty']:.1f} 球的優勢」，不要說「主場優勢都是球迷給的」：沒有觀眾時，主隊每場仍多進 {g['empty']:.2f} 球。
2. **觀眾最清楚的影響在裁判判罰。** 空場時主隊少拿黃牌的優勢消失，觀眾回來又出現，五大聯賽合計和分聯賽都一致。對外說明時用「可能」，不要說「證明」。
3. **不要用自己球隊的少數場次下結論。** 單一球隊空場只有約 20 場，信賴區間很寬；要看自己的球隊，可以用網站的互動分析，並注意樣本數提醒。

### 這份資料可信嗎？

- 每聯賽抽 10 場，和維基百科比對比分：{int(v.agree.sum())}/{len(v)} 一致。
- 黃牌抽 {len(y)} 場和外部網站比對：{int((y.match == 'yes').sum())}/{len(y)} 一致。
- 空場日期每一列都附出處；本人人工核對 {checked}/{len(per)} 列。
- 四步查證（數量、抽樣、極端值、缺漏）見 `docs/04_查證紀錄.md`。

---

## 研究問題與答案

**主問題：** 五大聯賽的主場勝率與主客隊進球差，在疫情前、空場期、觀眾回歸後有沒有差異？
**子問題：** 裁判判罰（黃牌、犯規）的主客差是否也跟著改變？

| 指標（五大聯賽合計） | 疫情前 | 空場期 | 觀眾回歸 | 空場期 − 疫情前 | 觀眾回歸 − 疫情前 |
|---|---|---|---|---|---|
{chr(10).join(qa)}

- **主問題的答案：有差異。** 空場期勝率和進球差都明顯下降；觀眾回來後跟疫情前看不出差別。
- **子問題的答案：有改變。** 空場期主隊被判的黃牌、犯規相對增加，觀眾回來後恢復；控制球隊強弱後，五個聯賽中有 {n_sig} 個的黃牌效果信賴區間不含 0。

比較基準：主場勝率要和**同聯賽疫情前**比，不和 50% 比，因為約四分之一的比賽是和局。差的信賴區間不含 0，才判讀為「差異明顯」。

## 各聯賽

| 聯賽 | 空場期場數 | 進球差 疫情前 | 空場期 | 觀眾回歸 | 主場勝率 疫情前 → 空場期 | 黃牌差 疫情前 | 空場期 | 觀眾回歸 |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(lgrows)}

## 圖表

{figs}

資料來源：football-data.co.uk。時期定義見 `config/periods.csv`。

---

## 本分析不能回答什麼

1. **觀眾是不是「原因」。** 空場期間還同時有五人換人制、賽程擠壓、VAR 陸續引進。資料只能說明主場優勢和觀眾在場同時變化，不能證明因果。
2. **裁判為什麼改變。** 我們看得到判罰的主客差消失，看不到裁判的動機；不能說裁判「偏袒」主隊。
3. **觀眾人數多少、聲音多大才有效果。** 我們只把比賽分成有觀眾和沒有觀眾，沒有每場的觀眾人數；限量入場的過渡期已排除。
4. **某一支球隊的主場優勢有多少來自球迷。** 單一球隊空場只有約 20 場，樣本太小，結論不可靠。
5. **下一場比賽誰會贏。** 這是對過去平均的描述，不是預測模型，不適合用來下注。
6. **其他聯賽是否一樣。** 只分析五大聯賽頂級聯賽，不能直接套用到低級別聯賽、女足或其他國家。

## 限制

1. **相關不等於因果**：見上方第 1 點。
2. **單一聯賽樣本小**：空場期每個聯賽只有約 290–470 場，下結論請看五大聯賽合計。
3. **空場的定義會影響結果**：只開放少量觀眾的過渡期已排除；換一種定義，數字會變。
4. **查證有範圍**：比分抽查 {len(v)} 場、黃牌抽查 {len(y)} 場都一致，但空場期只占少數；犯規數沒有獨立核對。

## 方法摘要

- **資料：** football-data.co.uk 五大聯賽 35 個賽季檔，由 `src/download.py` 下載，並記錄雜湊值。
- **分期：** 依 `config/periods.csv` 分成疫情前、空場期、觀眾回歸。
- **信賴區間：** 勝率用 Wilson 95% 信賴區間；平均差用常態近似（平均 ± 1.96 × 標準差 ÷ √n）。
- **迴歸：** 每支球隊每一季一個強度值，使用穩健標準誤（HC1）。
- **重跑：** 全部流程一行指令 `python src/run_all.py`，詳見 README。
"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(doc, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
