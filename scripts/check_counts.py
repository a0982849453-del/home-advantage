"""Row-count check, run automatically by the Claude Code hook in .claude/settings.json.

Exit 0 = all good (or nothing to check yet); exit 2 = mismatch (stderr is shown to Claude).
Usage:  python scripts/check_counts.py
"""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
KNOWN_SHORT = {("Ligue 1", "2019/20"): 279}  # season cancelled 28 Apr 2020


def main():
    errors, notes = [], []
    f = ROOT / "data" / "matches.csv"
    if not f.exists():
        return 0
    m = pd.read_csv(f)

    # 1. Every league-season is a full double round robin: n_teams * (n_teams - 1)
    for (lg, ss), g in m.groupby(["league", "season"]):
        teams = pd.unique(g[["HomeTeam", "AwayTeam"]].values.ravel())
        want = KNOWN_SHORT.get((lg, ss), len(teams) * (len(teams) - 1))
        if len(g) != want:
            errors.append(f"{lg} {ss}: {len(g)} matches, expected {want}")
    dup = m.duplicated(["league", "Date", "HomeTeam", "AwayTeam"]).sum()
    if dup:
        errors.append(f"{dup} duplicate matches")
    notes.append(f"matches.csv {len(m)} rows, {m.groupby(['league', 'season']).ngroups} league-seasons")

    # 2. Period file covers every match, and the table's n adds up to it
    fp, ft = ROOT / "data" / "matches_with_period.csv", ROOT / "output" / "home_advantage_table.csv"
    if fp.exists():
        p = pd.read_csv(fp)
        if len(p) != len(m):
            errors.append(f"matches_with_period.csv has {len(p)} rows, matches.csv has {len(m)}: rerun analyze.py")
        if ft.exists():
            t = pd.read_csv(ft)
            want = p[p.period.isin(["pre", "empty", "return"])].groupby("league").size()
            got = t[t.league != "五大聯賽合計"].groupby("league").n.sum()
            if not want.equals(got.astype(int).reindex(want.index)):
                errors.append(f"table n per league {got.to_dict()} != data {want.to_dict()}")
            if t[t.league == "五大聯賽合計"].n.sum() != want.sum():
                errors.append("五大聯賽合計 n does not equal the sum of the five leagues")
            notes.append(f"table n ok: pre/empty/return = {p.period.value_counts().reindex(['pre', 'empty', 'return']).tolist()}")

    if errors:
        print("Row-count check FAILED:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 2
    print("Row-count check OK: " + "; ".join(notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
