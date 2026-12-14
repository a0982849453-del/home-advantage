"""Print a slide deck to a landscape 16:9 PDF (no animation, no speaker notes).

  python src/make_slides_pdf.py          6-slide results deck  slides/project -> outputs/簡報_橫式.pdf
  python src/make_slides_pdf.py report   12-slide report deck  slides/report  -> outputs/情報報告簡報.pdf

Reads deck.json for the slide order and every CSS file it lists under format.shared. Needs Microsoft Edge and an internet
connection (the Oswald and Noto Sans TC fonts come from Google Fonts).
Writes outputs/簡報_橫式.pdf.  Usage:  python src/make_slides_pdf.py
"""
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_pdf import print_pdf, ROOT

DECKS = {"project": ("簡報_橫式.pdf"), "report": ("情報報告簡報.pdf")}
VIEW = """* { margin: 0 }
body { font: 32px/1.2 sans-serif }
body > section { width: 1920px !important; height: 1080px !important; overflow: hidden !important; box-sizing: border-box !important; position: relative; isolation: isolate; break-after: page }
section[hidden], aside, noscript { display: none !important }
h1 { font-size: 96px; font-weight: 600 } h2 { font-size: 64px; font-weight: 600 } h3 { font-size: 44px; font-weight: 600 }
p, li, h1, h2, h3, td, th { overflow-wrap: break-word; text-wrap: pretty }
table { width: 100%; border-collapse: separate; border-spacing: 0; border: solid #0003; border-width: 2px 0 0 2px }
th, td { padding: .35em .6em; text-align: left; border: solid #0003; border-width: 0 2px 2px 0 }
x-shape, x-icon, x-embed { display: block }
section > svg:first-child { z-index: -1 }
x-shape[kind=ellipse] { border-radius: 50% }
@page { size: 1920px 1080px; margin: 0 }
* { -webkit-print-color-adjust: exact; print-color-adjust: exact }
.rise { animation: none !important }"""


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "project"
    DECK, OUT = ROOT / "slides" / name, ROOT / "outputs" / DECKS[name]
    deck = json.loads((DECK / "deck.json").read_text(encoding="utf-8"))
    fonts = "".join(f'<link rel="stylesheet" href="{f["href"].replace("display=swap", "display=block")}">'
                    for f in deck.get("faces", {}).values())
    shared = deck.get("format", {}).get("shared") or [f"{name}/deck.css"]
    css = "\n".join((ROOT / "slides" / f).read_text(encoding="utf-8") for f in shared)
    slides = "\n".join((DECK / "slides" / f"{s}.html").read_text(encoding="utf-8") for s in deck["order"])
    page = (f'<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">{fonts}'
            f"<style>{VIEW}</style><style>{css}</style><style>.rise{{animation:none !important}}</style>"
            f"</head><body>{slides}</body></html>")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        html = Path(tmp) / "deck.html"
        html.write_text(page, encoding="utf-8")
        print_pdf(html, OUT, Path(tmp) / "profile")
    print(f"{len(deck['order'])} slides")


if __name__ == "__main__":
    main()
