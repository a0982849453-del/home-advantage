"""Build the one-page briefing as a self-contained web page.

Reads output/home_advantage_table.csv and output/regression.csv, fills them into
scripts/page_template.html, writes output/summary.html. Every chart and number on the
page is drawn from these two CSVs, so rerunning analyze.py + regression.py + this script
keeps the page in step with the data.
Usage:  python scripts/build_page.py
"""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def records(path):
    df = pd.read_csv(path)
    num = df.select_dtypes("number").columns
    df[num] = df[num].round(6)
    return df.to_dict(orient="records")


def main():
    data = {"t": records(ROOT / "output" / "home_advantage_table.csv"),
            "r": records(ROOT / "output" / "regression.csv")}
    html = (ROOT / "scripts" / "page_template.html").read_text(encoding="utf-8")
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out = ROOT / "output" / "summary.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}: {len(data['t'])} table rows, {len(data['r'])} regression rows")


if __name__ == "__main__":
    main()
