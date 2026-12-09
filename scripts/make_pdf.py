"""Turn output/summary.html into two PDFs with Microsoft Edge (installed on Windows).

  output/summary.pdf           one A4 page, print layout (black on white, condensed notes)
  output/summary_A4_color.pdf  the on-screen colour layout, split over A4 pages

Run build_page.py first.  Usage:  python scripts/make_pdf.py
"""
from pathlib import Path
import re
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
EDGE = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")]

# Colour version: drop the one-page print rules, keep the screen look, break cleanly between blocks
# (applies to all media, so the browser window at A4 content width lays out exactly as the page will print)
COLOUR_PRINT = """/* A4 colour: screen look laid out for a 190mm (718px) wide page, background colours kept */
@page{size:A4;margin:10mm}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-size:14px}
.band{padding:18px 16px}
h1{font-size:32px}
h2{font-size:21px}
.lede{font-size:15px}
.hero .wrap{grid-template-columns:minmax(0,.8fr) minmax(0,1.3fr);gap:18px}
h1{font-size:28px}
.lede{font-size:13.5px}
.board{overflow:visible;padding:8px 8px 4px}
.board th,.board td{padding:4px 5px}
.board th{font-size:11px}
.board th b{font-size:14px}
.board td:first-child{font-size:12px}
.board td.num{font-size:19px}
.board td small{font-size:10px}
.pan figcaption{display:block}
.pan figcaption span{display:block}
section{break-inside:avoid}
.multi{grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}
.pan figcaption,.pan figcaption b{font-size:12px}
.fig{height:190px}
svg text{font-size:12px}
.notes{grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;font-size:13px}
.two{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:20px}
.fpr{grid-template-columns:5.5em minmax(0,1fr) minmax(0,1fr);gap:12px;padding:5px 0}
.traps{grid-template-columns:repeat(3,minmax(0,1fr));gap:12px 18px}
.traps li{font-size:13px}
table.def{font-size:13px}
footer{font-size:12px}
figure,.multi,.fp,.fpr,tr,.traps li,.board,.notes p,table.def{break-inside:avoid}
h2,.sub{break-after:avoid}
</style>"""


def edge():
    for p in EDGE:
        if p.exists():
            return p
    raise SystemExit("Microsoft Edge not found: open summary.html in a browser and print to PDF instead")


def print_pdf(html: Path, pdf: Path, profile: Path):
    pdf.unlink(missing_ok=True)
    subprocess.run([str(edge()), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={profile}", "--window-size=718,1100", "--virtual-time-budget=6000",
                    f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True)
    # Edge can return before the file is written: wait until it exists and stops growing
    size = -1
    for _ in range(120):
        time.sleep(0.5)
        if pdf.exists() and pdf.stat().st_size == size > 0:
            print(f"wrote {pdf.relative_to(ROOT)}")
            return
        size = pdf.stat().st_size if pdf.exists() else -1
    raise SystemExit(f"Edge did not write {pdf.name} within 60 s")


def main():
    src = OUT / "summary.html"
    html = src.read_text(encoding="utf-8")
    colour = re.sub(r"/\* print: one A4 page.*?</style>", lambda _: COLOUR_PRINT, html, count=1, flags=re.S)
    if colour == html:
        raise SystemExit("print block not found in summary.html: was page_template.html changed?")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:  # Edge may still hold its lockfile
        tmp = Path(tmp)
        print_pdf(src, OUT / "summary.pdf", tmp / "profile1")
        colour_html = tmp / "summary_colour.html"
        colour_html.write_text(colour, encoding="utf-8")
        print_pdf(colour_html, OUT / "summary_A4_color.pdf", tmp / "profile2")


if __name__ == "__main__":
    main()
