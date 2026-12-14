"""Build the one-page briefing as a self-contained web page.

Reads outputs/home_advantage_table.csv and outputs/regression.csv, fills them into
src/page_template.html, writes outputs/summary.html. Every chart and number on the
page is drawn from these two CSVs, so rerunning analyze.py + regression.py + this script
keeps the page in step with the data.
Usage:  python src/build_page.py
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
    data = {"t": records(ROOT / "outputs" / "home_advantage_table.csv"),
            "r": records(ROOT / "outputs" / "regression.csv")}
    html = (ROOT / "src" / "page_template.html").read_text(encoding="utf-8")
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out = ROOT / "outputs" / "summary.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}: {len(data['t'])} table rows, {len(data['r'])} regression rows")


if __name__ == "__main__":
    main()
