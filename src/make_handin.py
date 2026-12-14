"""Build outputs/作業上傳/: four files that can be uploaded separately to the course assignment area.

1_PRD.pdf, 2_CLAUDE.md.pdf, 3_Skill.pdf are printed from the site's document pages (site/doc-*.html,
which build_site.py renders from PRD.md, CLAUDE.md and SKILL.md), and 4_網站連結.html opens the live site.
Run after build_site.py.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_pdf import ROOT, print_pdf  # noqa: E402

SITE_URL = "https://a0982849453-del.github.io/home-advantage/"
REPO = "https://github.com/a0982849453-del/home-advantage"
OUT = ROOT / "outputs" / "作業上傳"
DOCS = [("doc-prd.html", "1_PRD.pdf"), ("doc-claude.html", "2_CLAUDE.md.pdf"), ("doc-skill.html", "3_Skill.pdf")]

LINK_PAGE = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>網站：沒有觀眾，主場優勢還在嗎？</title>
<meta http-equiv="refresh" content="3;url={SITE_URL}">
<style>body{{font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif;max-width:640px;margin:60px auto;padding:0 20px;line-height:1.7;color:#16201a}}
h1{{font-size:26px}}a.go{{display:inline-block;background:#1f5a3a;color:#fff;padding:12px 22px;border-radius:6px;text-decoration:none;font-weight:700;font-size:18px}}
li{{margin:6px 0}}</style></head><body>
<h1>沒有觀眾，主場優勢還在嗎？</h1>
<p>3 秒後自動開啟專題網站；沒有自動開啟的話，請點下面的按鈕。</p>
<p><a class="go" href="{SITE_URL}">開啟專題網站 →</a></p>
<ul>
<li>網站首頁：<a href="{SITE_URL}">{SITE_URL}</a></li>
<li>互動分析（自己輸入問題分析）：<a href="{SITE_URL}site/analyze.html">{SITE_URL}site/analyze.html</a></li>
<li>專案文件（PRD、CLAUDE.md、Skill）：<a href="{SITE_URL}site/docs.html">{SITE_URL}site/docs.html</a></li>
<li>GitHub 儲存庫：<a href="{REPO}">{REPO}</a></li>
</ul></body></html>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for i, (page, name) in enumerate(DOCS):
            print_pdf(ROOT / "site" / page, OUT / name, Path(tmp) / f"profile{i}")
    (OUT / "4_網站連結.html").write_text(LINK_PAGE, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} (4 files)")


if __name__ == "__main__":
    main()
