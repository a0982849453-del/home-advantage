"""Download football-data.co.uk results for the big-5 leagues and merge them.

Fetching is cached, throttled, retried and logged (see src/fetch.py). Raw files stay in data/raw/
and are not committed: the source states no redistribution licence, so data/checksums.csv records the
SHA-256 of every file we analysed instead. The referee's name is dropped (not needed, personal data).
Source: https://www.football-data.co.uk/ (credited in README and on the website).
Usage:  python src/download.py
"""
from pathlib import Path
import csv
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
LEAGUES = {"E0": "Premier League", "D1": "Bundesliga", "I1": "Serie A", "SP1": "La Liga", "F1": "Ligue 1"}
SEASONS = ["1718", "1819", "1920", "2021", "2122", "2223", "2324"]
URL = "https://www.football-data.co.uk/mmz4281/{season}/{code}.csv"
KEEP = ["Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR",
        "HS", "AS", "HF", "AF", "HY", "AY", "HR", "AR"]
CHECKSUMS = ROOT / "data" / "checksums.csv"


def get(season, code):
    path = RAW / f"{season}_{code}.csv"
    return path, fetch.get(URL.format(season=season, code=code), path)


def check_hashes(paths):
    """Compare files with data/checksums.csv; write the file on the first run."""
    rows = [(p.name, URL.format(season=p.stem[:4], code=p.stem[5:]), p.stat().st_size, fetch.sha256(p)) for p in paths]
    if not CHECKSUMS.exists():
        with CHECKSUMS.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([("file", "url", "bytes", "sha256"), *rows])
        print(f"wrote {CHECKSUMS.relative_to(ROOT)}")
        return
    want = {r["file"]: r["sha256"] for r in csv.DictReader(CHECKSUMS.open(encoding="utf-8"))}
    bad = [n for n, _, _, h in rows if want.get(n) != h]
    if bad:
        print(f"WARNING: {len(bad)} file(s) differ from data/checksums.csv (the source may have corrected them): {', '.join(bad)}")
    else:
        print(f"all {len(rows)} raw files match data/checksums.csv")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    frames, paths = [], []
    for season in SEASONS:
        for code, name in LEAGUES.items():
            path, how = get(season, code)
            paths.append(path)
            df = pd.read_csv(path, encoding="latin-1", on_bad_lines="skip")
            df = df.dropna(subset=["HomeTeam", "FTHG"])  # files end with blank rows
            df = df[[c for c in KEEP if c in df.columns]].copy()
            df["season"] = f"20{season[:2]}/{season[2:]}"
            df["league"] = name
            df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed")
            print(f"{season} {code:3} {how:10} {len(df):4} matches")
            frames.append(df)
    check_hashes(paths)
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(ROOT / "data" / "matches.csv", index=False)
    print(f"merged {len(out)} matches -> data/matches.csv")


if __name__ == "__main__":
    main()
