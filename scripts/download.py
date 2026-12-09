"""Download football-data.co.uk results for the big-5 leagues and merge them.

Cached: a file already in data/raw is never downloaded again. Delete it to refresh.
Source: https://www.football-data.co.uk/ (please credit it when you publish).
Usage:  python scripts/download.py
"""
from pathlib import Path
import requests
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
LEAGUES = {"E0": "Premier League", "D1": "Bundesliga", "I1": "Serie A", "SP1": "La Liga", "F1": "Ligue 1"}
SEASONS = ["1718", "1819", "1920", "2021", "2122", "2223", "2324"]
URL = "https://www.football-data.co.uk/mmz4281/{season}/{code}.csv"
KEEP = ["Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR",
        "HS", "AS", "HF", "AF", "HY", "AY", "HR", "AR", "Referee"]


def fetch(season, code):
    path = RAW / f"{season}_{code}.csv"
    if path.exists():
        return path, "cached"
    r = requests.get(URL.format(season=season, code=code), timeout=30)
    r.raise_for_status()
    path.write_bytes(r.content)
    return path, "downloaded"


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    frames = []
    for season in SEASONS:
        for code, name in LEAGUES.items():
            path, how = fetch(season, code)
            df = pd.read_csv(path, encoding="latin-1", on_bad_lines="skip")
            df = df.dropna(subset=["HomeTeam", "FTHG"])  # files end with blank rows
            df = df[[c for c in KEEP if c in df.columns]].copy()
            df["season"] = f"20{season[:2]}/{season[2:]}"
            df["league"] = name
            df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed")
            print(f"{season} {code:3} {how:10} {len(df):4} matches")
            frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(ROOT / "data" / "matches.csv", index=False)
    print(f"merged {len(out)} matches -> data/matches.csv")


if __name__ == "__main__":
    main()
