"""Spot-check: 10 random matches per league vs. English Wikipedia's season results table.

Wikipedia pages are cached in data/wiki/. Writes outputs/verification_sample.csv
(each row has a clickable Wikipedia link so a person can re-check it by eye).
Usage:  python src/verify_sample.py
"""
from pathlib import Path
import difflib, re, unicodedata
from urllib.parse import quote
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WIKI = ROOT / "data" / "wiki"
TITLE = {"Premier League": "{s}_Premier_League", "Bundesliga": "{s}_Bundesliga", "Serie A": "{s}_Serie_A",
         "La Liga": "{s}_La_Liga", "Ligue 1": "{s}_Ligue_1"}
# football-data short names that fuzzy matching gets wrong
ALIAS = {"Man United": "Manchester United", "Man City": "Manchester City", "Wolves": "Wolverhampton",
         "Nott'm Forest": "Nottingham Forest", "Sheffield Weds": "Sheffield Wednesday",
         "Ath Madrid": "Atletico Madrid", "Ath Bilbao": "Athletic Bilbao", "Sociedad": "Real Sociedad",
         "Betis": "Real Betis", "Espanol": "Espanyol", "Vallecano": "Rayo Vallecano", "Celta": "Celta Vigo",
         "M'gladbach": "Monchengladbach", "Ein Frankfurt": "Eintracht Frankfurt", "FC Koln": "Koln",
         "Paris SG": "Paris Saint-Germain", "St Etienne": "Saint-Etienne", "Inter": "Internazionale",
         "Milan": "AC Milan", "Spal": "SPAL", "Bielefeld": "Arminia Bielefeld", "Greuther Furth": "Greuther Furth",
         "Fortuna Dusseldorf": "Fortuna Dusseldorf", "Hertha": "Hertha BSC", "Leverkusen": "Bayer Leverkusen"}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", "", s).strip()


def wiki_results(title):
    path = WIKI / f"{title}.txt"
    # /wiki/<title>?action=raw: robots.txt disallows /w/ (index.php) for generic clients, but allows /wiki/
    fetch.get(f"https://en.wikipedia.org/wiki/{quote(title)}?action=raw", path, text=True)
    text = path.read_text(encoding="utf-8")
    block = text[text.lower().index("{{#invoke:sports results"):]
    names = {k: re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", v).replace("{{nowrap|", "").replace("}}", "").strip()
             for k, v in re.findall(r"\|\s*name_(\w+)\s*=\s*([^\n]+)", block)}
    scores = {(a, b): re.search(r"(\d+)\s*[–-]\s*(\d+)", v).groups()
              for a, b, v in re.findall(r"\|\s*match_([^\W_]+)_([^\W_]+)\s*=\s*([^\n]+)", block)
              if re.search(r"\d+\s*[–-]\s*\d+", v)}
    return names, scores


def pick(fd_name, names):
    target = norm(ALIAS.get(fd_name, fd_name))
    best = max(names, key=lambda k: difflib.SequenceMatcher(None, target, norm(names[k])).ratio()
               + (0.5 if target in norm(names[k]) else 0))
    return best


def main():
    WIKI.mkdir(parents=True, exist_ok=True)
    m = pd.read_csv(ROOT / "data" / "matches_with_period.csv")
    sample = m.groupby("league", group_keys=False).sample(10, random_state=2026)
    rows = []
    for r in sample.itertuples():
        title = TITLE[r.league].format(s=r.season.replace("/", "–"))
        names, scores = wiki_results(title)
        h, a = pick(r.HomeTeam, names), pick(r.AwayTeam, names)
        wh, wa = map(int, scores.get((h, a), (-1, -1)))
        rows.append({"league": r.league, "season": r.season, "date": r.Date[:10], "period": r.period,
                     "home": r.HomeTeam, "away": r.AwayTeam, "fd_score": f"{int(r.FTHG)}-{int(r.FTAG)}",
                     "wiki_home": names[h], "wiki_away": names[a], "wiki_score": f"{wh}-{wa}",
                     "agree": (wh, wa) == (int(r.FTHG), int(r.FTAG)),
                     "wiki_url": f"https://en.wikipedia.org/wiki/{quote(title)}#Results"})
    out = pd.DataFrame(rows)
    # data/sample/: the same 50 matches, factual fields only (no betting odds, no referee), for the hand-in
    keep = ["league", "season", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "HS", "AS", "HF", "AF", "HY", "AY", "HR", "AR", "period"]
    (ROOT / "data" / "sample").mkdir(parents=True, exist_ok=True)
    sample[keep].assign(Date=sample.Date.str[:10]).to_csv(ROOT / "data" / "sample" / "matches_sample.csv", index=False)
    out.to_csv(ROOT / "outputs" / "verification_sample.csv", index=False, encoding="utf-8-sig")
    print(out[["league", "season", "home", "away", "fd_score", "wiki_home", "wiki_away", "wiki_score", "agree"]].to_string(index=False))
    print(f"\n{out.agree.sum()}/{len(out)} scores agree")


if __name__ == "__main__":
    main()
