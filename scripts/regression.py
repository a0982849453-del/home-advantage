"""Extension: did home advantage drop in the empty period once team strength is held fixed?

Model (OLS, robust SE), one row per match:
  y = a_league + b1*empty + b2*return + strength(home team-season) - strength(away team-season) + e
a_league = baseline home advantage before COVID. b1 = change in the empty period, comparing
matches between the same teams in the same season. Teams are re-rated every season, so promoted
or improved sides don't skew the comparison.
Writes output/regression.csv.  Usage:  python scripts/regression.py
"""
from pathlib import Path
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parent.parent
OUTCOMES = {"goal_diff": "進球差", "yellow_diff": "黃牌差"}


def design(d, by_league):
    hk = d.league + "|" + d.season + "|" + d.HomeTeam
    ak = d.league + "|" + d.season + "|" + d.AwayTeam
    teams = (pd.get_dummies(hk, dtype=float).sub(pd.get_dummies(ak, dtype=float), fill_value=0))
    # strength is only defined up to a constant within a league-season: drop one team per group
    first = pd.Series(teams.columns).groupby(pd.Series(teams.columns).str.rsplit("|", n=1).str[0]).first()
    teams = teams.drop(columns=first.values)
    X = pd.DataFrame({"empty": (d.period == "empty").astype(float),
                      "return": (d.period == "return").astype(float)}, index=d.index)
    if by_league:
        X = X.join(pd.get_dummies(d.league, prefix="base", dtype=float))
    else:
        X.insert(0, "const", 1.0)
    return X.join(teams)


def fit(d, y, by_league):
    res = sm.OLS(d[y].astype(float), design(d, by_league)).fit(cov_type="HC1")
    ci = res.conf_int()
    raw = d[d.period == "empty"][y].mean() - d[d.period == "pre"][y].mean()
    return {"raw_empty_minus_pre": raw, "empty_coef": res.params["empty"],
            "empty_lo": ci.loc["empty", 0], "empty_hi": ci.loc["empty", 1], "empty_p": res.pvalues["empty"],
            "return_coef": res.params["return"], "return_lo": ci.loc["return", 0], "return_hi": ci.loc["return", 1],
            "n": int(res.nobs)}


def main():
    m = pd.read_csv(ROOT / "data" / "matches_with_period.csv")
    m = m[m.period.isin(["pre", "empty", "return"])].reset_index(drop=True)
    m["goal_diff"], m["yellow_diff"] = m.FTHG - m.FTAG, m.HY - m.AY
    rows = []
    for y in OUTCOMES:
        rows.append({"outcome": y, "league": "五大聯賽合計", **fit(m, y, by_league=True)})
        for lg, g in m.groupby("league"):
            rows.append({"outcome": y, "league": lg, **fit(g.reset_index(drop=True), y, by_league=False)})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "output" / "regression.csv", index=False, float_format="%.6f")
    print(out.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
