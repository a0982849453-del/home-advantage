"""Home-advantage metrics by league and period, with 95% confidence intervals.

Reads data/matches.csv + config/periods.csv. Writes:
  data/matches_with_period.csv, output/home_advantage_table.csv, output/fig_*.png
Usage:  python scripts/analyze.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
PERIODS = ["pre", "empty", "return"]  # "partial" and transition matches are excluded from comparisons
LABEL = {"pre": "疫情前", "empty": "空場", "return": "觀眾回歸"}
COLOR = {"pre": "#4C72B0", "empty": "#C44E52", "return": "#55A868"}
LEAGUES = ["Premier League", "Bundesliga", "Serie A", "La Liga", "Ligue 1", "五大聯賽合計"]
plt.rcParams["font.family"] = ["Microsoft JhengHei", "sans-serif"]


def assign_periods(m, p):
    """Later rows in periods.csv override earlier ones; unmatched matches -> 'excluded'."""
    m["period"] = "excluded"
    for r in p.itertuples():
        mask = (m.league == r.league) & m.Date.between(pd.Timestamp(r.start), pd.Timestamp(r.end))
        m.loc[mask, "period"] = r.period
    return m


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def mean_ci(x):
    se = x.std(ddof=1) / np.sqrt(len(x))  # shortcut: normal approx, fine for n > 100
    return x.mean(), x.mean() - 1.96 * se, x.mean() + 1.96 * se


def summarise(g):
    n = len(g)
    hw = (g.FTR == "H").sum()
    lo, hi = wilson(hw, n)
    row = {"n": n, "home_win": hw / n, "home_win_lo": lo, "home_win_hi": hi,
           "draw": (g.FTR == "D").mean(), "away_win": (g.FTR == "A").mean()}
    for name, x in {"goal_diff": g.FTHG - g.FTAG, "yellow_diff": g.HY - g.AY,
                    "foul_diff": g.HF - g.AF, "shot_diff": g.HS - g.AS}.items():
        row[name], row[name + "_lo"], row[name + "_hi"] = mean_ci(x.astype(float))
    return pd.Series(row)


def plot(t, metric, title, ylabel, fname, ref=None):
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for i, per in enumerate(PERIODS):
        s = t[t.period == per].set_index("league").reindex(LEAGUES)
        x = np.arange(len(LEAGUES)) + (i - 1) * 0.25
        ax.errorbar(x, s[metric], yerr=[s[metric] - s[metric + "_lo"], s[metric + "_hi"] - s[metric]],
                    fmt="o", capsize=4, color=COLOR[per], label=LABEL[per])
        for xi, yi, ni in zip(x, s[metric + "_hi"], s.n):
            if pd.notna(ni):
                ax.annotate(f"n={int(ni)}", (xi, yi), textcoords="offset points", xytext=(0, 3),
                            ha="center", fontsize=7, color="gray")
    if ref is not None:
        ax.axhline(ref, color="black", lw=0.8, ls="--")
    ax.set_xticks(range(len(LEAGUES)), LEAGUES)
    ax.set_ylabel(ylabel)
    ax.set_title(title + "（點＝估計值，線＝95% 信賴區間）")
    ax.legend()
    fig.text(0.01, 0.01, "資料來源：football-data.co.uk，2017/18–2023/24", fontsize=8, color="gray")
    fig.tight_layout()
    fig.savefig(OUT / fname, dpi=150)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    m = pd.read_csv(ROOT / "data" / "matches.csv", parse_dates=["Date"])
    m = assign_periods(m, pd.read_csv(ROOT / "config" / "periods.csv"))
    m.to_csv(ROOT / "data" / "matches_with_period.csv", index=False)
    print(m.groupby(["league", "period"]).size().unstack(fill_value=0))

    use = m[m.period.isin(PERIODS)]
    t = pd.concat([use.groupby(["league", "period"]).apply(summarise, include_groups=False),
                   use.assign(league="五大聯賽合計").groupby(["league", "period"]).apply(summarise, include_groups=False)])
    t = t.reset_index()
    t.to_csv(OUT / "home_advantage_table.csv", index=False, float_format="%.6f")

    plot(t, "home_win", "主場勝率", "主隊獲勝比例", "fig_home_win.png")
    plot(t, "goal_diff", "主客進球差（主減客）", "每場平均進球差", "fig_goal_diff.png", ref=0)
    plot(t, "yellow_diff", "黃牌主客差（主減客）", "每場平均黃牌差", "fig_yellow_diff.png", ref=0)
    plot(t, "foul_diff", "犯規主客差（主減客）", "每場平均犯規差", "fig_foul_diff.png", ref=0)

    show = t[t.league == "五大聯賽合計"][["period", "n", "home_win", "home_win_lo", "home_win_hi",
                                         "goal_diff", "goal_diff_lo", "goal_diff_hi", "yellow_diff", "foul_diff"]]
    print(show.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
