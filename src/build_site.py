"""Build the project website (static HTML, no JavaScript) into site/.

Every number, chart and table is generated from the results files, so rerunning the
pipeline and then this script keeps the site in step with the data:
  outputs/home_advantage_table.csv, outputs/regression.csv, outputs/verification_sample.csv,
  outputs/yellow_card_check.csv, config/periods.csv
Pages: index (home), analyze (interactive tool, src/analyze_tool.js + site/data/matches.json),
results, model, method, verify, downloads.
GitHub Pages serves the repo root; the root index.html forwards to site/.
Usage:  python src/build_site.py
"""
from pathlib import Path
from datetime import date
from html import escape
import json
import re
import shutil
import subprocess
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mdlite

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
REPO = "https://github.com/a0982849453-del/home-advantage"
TOTAL = "五大聯賽合計"
ZH = {"Premier League": "英超", "La Liga": "西甲", "Bundesliga": "德甲", "Serie A": "義甲", "Ligue 1": "法甲",
      TOTAL: "五大合計"}
ORDER = [TOTAL, "Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"]
PER = ["pre", "empty", "return"]
PZH = {"pre": "疫情前", "empty": "空場期", "return": "觀眾回歸", "partial": "部分觀眾（排除）"}
METRICS = {
    "home_win": ("主場勝率", "主隊獲勝的比例。基準線是同聯賽疫情前的勝率，不是 50%，因為約四分之一是和局。", "pct"),
    "goal_diff": ("主客進球差", "每場主隊進球減客隊進球。0 代表沒有主場優勢。", "num"),
    "yellow_diff": ("黃牌主客差", "每場主隊黃牌減客隊黃牌。負數代表主隊少拿牌。", "num"),
    "foul_diff": ("犯規主客差", "每場主隊犯規減客隊犯規。負數代表主隊被判犯規較少。", "num"),
}
NAV = [("index.html", "首頁"), ("analyze.html", "互動分析"), ("results.html", "分期結果"), ("model.html", "控制球隊強弱"),
       ("method.html", "資料與定義"), ("verify.html", "查證紀錄"), ("downloads.html", "下載與重跑"), ("docs.html", "專案文件")]


# ---------- formatting ----------
def sg(x, d=2):
    s = f"{x:+.{d}f}"
    return s.replace("-", "−")


def pc(x, d=1):
    return f"{x * 100:.{d}f}%"


def fmt(kind, x):
    return pc(x) if kind == "pct" else sg(x)


def ci(kind, lo, hi):
    if kind == "pct":
        return f"{lo * 100:.1f}–{hi * 100:.1f}%"
    return f"{sg(lo)} 至 {sg(hi)}"


# ---------- page shell ----------
CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0c1410);--ink:light-dark(#13201a,#e6eee8);--mute:light-dark(#56645c,#9fb0a6);
--rule:light-dark(#dfe6e1,#26342c);--soft:light-dark(#f3f6f4,#131f18);--pitch:light-dark(#0f5a33,#0b3d24);--pitch2:light-dark(#11633a,#0d4429);
--pre:light-dark(#66737a,#a3afb5);--emp:light-dark(#c2410c,#ff8a4c);--ret:light-dark(#1f7a45,#4cc27a);--link:light-dark(#0f5a33,#7fd6a2)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 "Noto Sans TC","Microsoft JhengHei",system-ui,sans-serif}
a{color:var(--link);text-underline-offset:2px}
.w{max-width:1120px;margin:0 auto;padding:0 24px}
.num{font-family:"Barlow Condensed","Noto Sans TC",sans-serif;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
header.top{background:var(--pitch);color:#fff}
header.top .w{display:flex;gap:24px;align-items:center;flex-wrap:wrap;padding-top:12px;padding-bottom:12px}
.brand{font-weight:700;color:#fff;text-decoration:none;margin-right:auto}
header nav a{color:#d6ebdd;text-decoration:none;font-size:15px;margin-left:18px;white-space:nowrap}
header nav a[aria-current]{color:#fff;font-weight:700;border-bottom:2px solid #ffa466}
.hero{background:repeating-linear-gradient(90deg,var(--pitch) 0 90px,var(--pitch2) 90px 180px);color:#fff;padding:56px 0 48px}
.hero h1{font-size:clamp(32px,5vw,56px);line-height:1.1;margin:0 0 14px}
.hero p{max-width:40em;color:#e3f1e8;margin:0 0 10px;font-size:17px}
.kick{font-size:14px;font-weight:700;color:#ffa466;margin:0 0 8px;letter-spacing:.02em}
.ph{padding:40px 0 8px}
.ph h1{font-size:clamp(28px,3.6vw,40px);margin:0 0 8px;line-height:1.2}
.ph p{color:var(--mute);margin:0;max-width:52em}
section.s{padding:32px 0;border-bottom:1px solid var(--rule)}
section.s:last-of-type{border-bottom:0}
h2{font-size:clamp(22px,2.4vw,28px);line-height:1.25;margin:0 0 8px}
h3{font-size:18px;margin:0 0 6px}
.sub{color:var(--mute);margin:0 0 18px;max-width:58em}
.big{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:28px 0 0;max-width:720px}
.big div{background:rgba(255,255,255,.08);border-top:4px solid #a3afb5;padding:14px 16px}
.big div.e{border-top-color:#ffa466}.big div.r{border-top-color:#6fd39a}
.big .num{display:block;font-size:44px;line-height:1}
.big small{color:#d6ebdd;font-size:13px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}
.card{border:1px solid var(--rule);border-top:4px solid var(--emp);padding:18px 20px;background:var(--bg)}
.card p{margin:0 0 8px}
.card .more{font-size:14px}
.grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px 18px}
@media (max-width:900px){.grid3{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:560px){.grid3{grid-template-columns:1fr}.big{grid-template-columns:1fr}header nav a{margin:0 14px 0 0}}
figure{margin:0}
.pan{border-top:2px solid var(--ink);padding-top:6px}
.pan.all{border-top-color:var(--emp)}
.pan figcaption{display:flex;justify-content:space-between;gap:8px;font-size:14px}
.pan figcaption span{color:var(--mute)}
svg{display:block;width:100%;height:auto;overflow:visible}
svg text{font:600 13px "Barlow Condensed","Noto Sans TC",sans-serif;fill:var(--ink)}
svg text.ax{font-weight:400;fill:var(--mute)}
.lg{display:flex;gap:16px;flex-wrap:wrap;font-size:14px;color:var(--mute);margin:0 0 14px}
.lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:0}
.tw{overflow-x:auto;margin:18px 0 0}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:8px 10px 8px 0;border-bottom:1px solid var(--rule);vertical-align:top}
th{color:var(--mute);font-weight:400;border-bottom:2px solid var(--ink);white-space:nowrap}
td.r,th.r{text-align:right}
td small{color:var(--mute);display:block;font-size:12px;white-space:nowrap}
tr.e td:first-child,tr.e td:nth-child(2){color:var(--emp);font-weight:700}
.ok{color:var(--ret);font-weight:700}.no{color:var(--emp);font-weight:700}
.box{background:var(--soft);border-left:4px solid var(--emp);padding:14px 18px;margin:18px 0 0}
.box p{margin:0 0 6px}.box p:last-child{margin:0}
ul.lim{margin:0;padding:0;list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
ul.lim li{border-top:1px solid var(--rule);padding-top:10px}
ul.lim b{display:block}
code{font-size:14px;background:var(--soft);padding:1px 5px;border-radius:3px}
pre{background:var(--soft);padding:14px 16px;overflow-x:auto;font-size:14px;line-height:1.5}
.dl li{margin:0 0 10px}
.dl small{color:var(--mute)}
table.pt td:nth-child(-n+3){white-space:nowrap}
.cta{display:inline-block;background:#ffa466;color:#2a1203;font-weight:700;padding:10px 20px;border-radius:4px;text-decoration:none}
form.ask{background:var(--pitch);color:#fff;padding:20px;margin:0 0 6px}
form.ask .sub{color:#d6ebdd}form.ask .no{color:#ffb08a}
.qrow{display:flex;gap:8px;margin:8px 0}.qrow input{flex:1;min-width:0;font:inherit;font-size:17px;padding:10px 12px;border:0;border-radius:4px}
form.ask button[type=submit]{background:#ffa466;color:#2a1203}
.qex{margin:6px 0 0;font-size:14px}form.ask .ghost{color:#fff;border-color:rgba(255,255,255,.4);margin:4px 6px 0 0}
form.tool{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px 24px;background:var(--soft);padding:20px;border-top:4px solid var(--pitch)}
form.tool fieldset{border:0;margin:0;padding:0;min-width:0}
form.tool legend{font-weight:700;margin-bottom:6px;padding:0}
form.tool label{display:inline-flex;gap:6px;align-items:center;margin:0 14px 6px 0;white-space:nowrap}
form.tool select,form.tool input[type=text],form.tool input[type=date],form.tool input:not([type]){font:inherit;padding:6px 8px;border:1px solid var(--rule);background:var(--bg);color:var(--ink);border-radius:4px;max-width:100%}
.rg{display:flex;gap:6px;align-items:center;margin:0 0 6px;flex-wrap:wrap}.rg .rn{width:9em}
.wide{grid-column:1/-1}
button{font:inherit;font-weight:700;padding:8px 18px;border:0;border-radius:4px;background:var(--pitch);color:#fff;cursor:pointer}
button.ghost{background:transparent;color:var(--link);border:1px solid var(--rule);font-weight:400;padding:6px 12px;margin:0 8px 8px 0}
#out{margin-top:24px;min-height:200px}
.flow{display:flex;align-items:stretch;gap:10px;flex-wrap:wrap}
.flow .fl{flex:1 1 180px;display:flex;flex-direction:column;gap:2px;border:1px solid var(--rule);border-top:5px solid;padding:14px 16px;text-decoration:none;color:var(--ink);background:var(--bg)}
.flow .fl:hover{background:var(--soft)}.flow .fl b{font-size:20px}.flow small,.flow span{color:var(--mute);font-size:13px}
.flow .arr{align-self:center;font-size:24px;color:var(--mute)}
@media (max-width:760px){.flow .arr{display:none}}
.dcs{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px}
.dc{border:1px solid var(--rule);border-top:5px solid;padding:18px 20px;display:flex;flex-direction:column}
.dc h3{font-size:21px;margin:0 0 6px}.dc p{margin:0 0 8px}
.st{display:flex;gap:18px;margin:6px 0 4px}.st .num{display:block;font-size:34px;line-height:1}.st small{color:var(--mute);font-size:13px}
ul.toc{list-style:none;margin:0;padding:0;font-size:14px}ul.toc li{margin:0 0 4px}ul.toc li.l3{padding-left:14px;font-size:13px}
.meta{color:var(--mute);font-size:13px}
.btns{margin-top:auto;padding-top:10px}.bt{display:inline-block;background:var(--pitch);color:#fff;text-decoration:none;font-weight:700;padding:7px 14px;border-radius:4px;margin:0 8px 6px 0;font-size:14px}
.bt.ghost{background:transparent;color:var(--link);border:1px solid var(--rule);font-weight:400}
ol.steps{margin:0;padding-left:22px;max-width:58em}ol.steps li{margin:0 0 10px}
.doc{display:grid;grid-template-columns:230px minmax(0,1fr);gap:44px;padding-top:32px}
.side{position:sticky;top:16px;align-self:start;max-height:calc(100vh - 32px);overflow:auto;font-size:14px}
.dsw a{display:block;padding:6px 10px;border-left:3px solid var(--rule);text-decoration:none;color:var(--ink)}
.dsw a[aria-current]{border-left-color:var(--emp);font-weight:700;background:var(--soft)}
@media (max-width:820px){.doc{grid-template-columns:1fr;gap:12px}.side{position:static;max-height:none}.side ul.toc{display:none}}
.md{min-width:0;max-width:820px}.md h1{font-size:clamp(26px,3.4vw,36px);line-height:1.2;margin:0 0 6px}
.md h2{font-size:24px;margin:36px 0 10px;padding-top:18px;border-top:1px solid var(--rule)}
.md h3{font-size:19px;margin:24px 0 8px}.md p,.md li{max-width:50em}
.md blockquote{margin:16px 0;padding:10px 16px;background:var(--soft);border-left:4px solid var(--emp)}.md blockquote p{margin:0}
.md table{font-size:14px}.md td:first-child{white-space:nowrap}.md td,.md th{white-space:normal}.md hr{border:0;border-top:1px solid var(--rule);margin:24px 0}
.md pre code{background:none;padding:0}
dl.fm{display:grid;grid-template-columns:max-content 1fr;gap:6px 14px;background:var(--soft);padding:12px 16px;font-size:14px;margin:12px 0}
dl.fm dt{font-weight:700}dl.fm dd{margin:0}
.pn{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;border-top:1px solid var(--rule);margin-top:36px;padding-top:14px}
@media print{@page{size:A4;margin:14mm 14mm}
header.top nav,.side,.pn,footer{display:none!important}header.top{padding:6px 0}
.doc{display:block;padding-top:8px}.md{max-width:none}.md h2{break-after:avoid}.md tr,.md pre{break-inside:avoid}
.md pre{white-space:pre-wrap}a{color:inherit}body{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.qa{border:1px solid var(--rule);border-left:5px solid var(--emp);padding:16px 18px;margin:0 0 18px}
.qa .q{font-size:18px;font-weight:700;margin:0 0 6px}.qa .tag{display:inline-block;background:var(--pitch);color:#fff;font-size:13px;padding:1px 8px;border-radius:3px;margin-right:8px;vertical-align:2px}
.qa .a{font-size:17px;margin:0 0 10px}table.qt{margin:0 0 12px}table.qt td,table.qt th{vertical-align:top}table.qt small{color:var(--mute)}
.yes{color:var(--emp)}.nd{color:var(--mute)}
footer{background:var(--soft);color:var(--mute);font-size:14px;padding:24px 0;margin-top:24px}
footer p{margin:0 0 4px}
"""


def page(fname, title, body, hero=None, cur=None):
    nav = "".join(f'<a href="{h}"{" aria-current=page" if h == (cur or fname) else ""}>{t}</a>' for h, t in NAV)
    head = hero or ""
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}｜沒有觀眾，主場優勢還在嗎？</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Noto+Sans+TC:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css"></head><body>
<header class="top"><div class="w"><a class="brand" href="index.html">沒有觀眾，主場優勢還在嗎？</a><nav>{nav}</nav></div></header>
{head}<main class="w">{body}</main>
<footer><div class="w"><p>資料來源：<a href="https://www.football-data.co.uk/">football-data.co.uk</a> 歷年賽果（2017/18–2023/24 歐洲五大聯賽）。
空場期日期出處見<a href="method.html">資料與定義</a>。</p>
<p>本站所有數字由 <code>src/build_site.py</code> 從結果檔自動產生，最後產生日期 {date.today():%Y-%m-%d}。
原始碼與資料：<a href="{REPO}">GitHub</a>。</p></div></footer></body></html>"""


# ---------- charts ----------
COL = {"pre": "var(--pre)", "empty": "var(--emp)", "return": "var(--ret)"}


def panel(t, league, m, kind, lo_all, hi_all):
    """One small-multiple panel: 3 periods, point + 95% CI, values under the axis."""
    W, H, L, R, T, B = 300, 170, 34, 10, 10, 46
    d = t[t.league == league].set_index("period")
    span = hi_all - lo_all
    y = lambda v: T + (hi_all - v) / span * (H - T - B)
    xs = {p: L + (i + .5) * (W - L - R) / 3 for i, p in enumerate(PER)}
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(ZH[league])} {METRICS[m][0]}">']
    # axis ticks
    step = .05 if kind == "pct" else (.1 if span <= .9 else .2)
    v = (int(lo_all / step) - 1) * step
    while v <= hi_all + 1e-9:
        if v >= lo_all - 1e-9:
            lab = f"{v * 100:.0f}%" if kind == "pct" else (f"{v:+.1f}".replace("-", "−") if abs(v) > 1e-9 else "0")
            out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="var(--rule)"/>'
                       f'<text class="ax" x="{L - 4}" y="{y(v) + 4:.1f}" text-anchor="end">{lab}</text>')
        v += step
    ref = d.loc["pre", m] if kind == "pct" else 0.0
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(ref):.1f}" y2="{y(ref):.1f}" stroke="var(--mute)" stroke-dasharray="4 3"/>')
    for p in PER:
        r = d.loc[p]
        x = xs[p]
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y(r[m + "_lo"]):.1f}" y2="{y(r[m + "_hi"]):.1f}" '
                   f'stroke="{COL[p]}" stroke-width="3" stroke-linecap="round" opacity=".55"/>')
        fill = "var(--bg)" if p == "empty" else COL[p]
        out.append(f'<circle cx="{x:.1f}" cy="{y(r[m]):.1f}" r="6" fill="{fill}" stroke="{COL[p]}" stroke-width="3"/>')
        out.append(f'<text x="{x:.1f}" y="{H - 26}" text-anchor="middle" class="ax">{PZH[p]}</text>'
                   f'<text x="{x:.1f}" y="{H - 8}" text-anchor="middle" style="fill:{COL[p]}">{fmt(kind, r[m])}</text>')
    out.append("</svg>")
    n = " / ".join(f"{int(d.loc[p, 'n']):,}" for p in PER)
    cls = "pan all" if league == TOTAL else "pan"
    return f'<figure class="{cls}"><figcaption><b>{ZH[league]}</b><span>n = {n}</span></figcaption>{"".join(out)}</figure>'


def legend():
    return ('<p class="lg"><span><i style="background:var(--pre)"></i>疫情前</span>'
            '<span><i style="border:3px solid var(--emp);width:12px;height:12px"></i>空場期</span>'
            '<span><i style="background:var(--ret)"></i>觀眾回歸</span><span>直線＝95% 信賴區間；虛線＝比較基準</span></p>')


def forest(r, outcome, label):
    d = r[r.outcome == outcome].set_index("league").loc[ORDER]
    lo, hi = min(d.empty_lo.min(), 0) - .05, max(d.empty_hi.max(), 0) + .05
    W, L, R, rowh = 700, 80, 190, 36
    H = rowh * len(d) + 30
    x = lambda v: L + (v - lo) / (hi - lo) * (W - L - R)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">',
         f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="0" y2="{H - 24}" stroke="var(--mute)" stroke-dasharray="4 3"/>',
         f'<text class="ax" x="{x(0):.1f}" y="{H - 6}" text-anchor="middle">0（沒有變化）</text>']
    for i, (lg, row) in enumerate(d.iterrows()):
        yy = 18 + i * rowh
        sig = row.empty_lo > 0 or row.empty_hi < 0
        o.append(f'<text x="0" y="{yy + 4}" style="font-weight:{700 if lg == TOTAL else 600}">{ZH[lg]}</text>'
                 f'<line x1="{x(row.empty_lo):.1f}" x2="{x(row.empty_hi):.1f}" y1="{yy}" y2="{yy}" stroke="var(--emp)" stroke-width="4" stroke-linecap="round" opacity=".5"/>'
                 f'<circle cx="{x(row.empty_coef):.1f}" cy="{yy}" r="6" fill="{"var(--emp)" if sig else "var(--bg)"}" stroke="var(--emp)" stroke-width="3"/>'
                 f'<text x="{W - R + 12}" y="{yy + 4}">{sg(row.empty_coef)}<tspan class="ax"> ({sg(row.empty_lo)} 至 {sg(row.empty_hi)})</tspan></text>')
    o.append("</svg>")
    return "".join(o)



# ---------- project documents platform ----------
DOCS = [
    {"key": "prd", "file": "PRD.md", "page": "doc-prd.html", "name": "PRD", "full": "PRD 需求規格書", "role": "要做什麼",
     "who": "老師、組員、AI 代理", "color": "var(--emp)",
     "what": "研究問題、範圍與非目標、時期與指標的定義、每一項需求的驗收標準，以及規格為什麼改過。"},
    {"key": "claude", "file": "CLAUDE.md", "page": "doc-claude.html", "name": "CLAUDE.md", "full": "CLAUDE.md 工作規則", "role": "AI 怎麼做",
     "who": "AI 代理（Claude Code 開啟專案時自動讀取）", "color": "var(--pre)",
     "what": "執行順序與必須遵守的規則：數字不手打、人工簽名不能代填、用字不超出資料、各版本說法一致。"},
    {"key": "skill", "file": ".claude/skills/update-report/SKILL.md", "page": "doc-skill.html", "name": "Skill", "full": "Skill：update-report",
     "role": "怎麼重複做", "who": "AI 代理（說「重跑並更新報告」時啟用）", "color": "var(--ret)",
     "what": "把「改了資料或文字後，讓網站、PDF、簡報、逐字稿重新對齊」固定成 8 個步驟，附檢查與不能做的事。"},
]


def doc_link(u):
    if u.startswith(("http://", "https://", "#")):
        return u
    for d in DOCS:
        if u == d["file"] or u.endswith("/" + d["file"]) or u == Path(d["file"]).name and d["key"] != "skill":
            return d["page"]
    return f"{REPO}/blob/main/{u.lstrip('./')}"


def doc_info(d):
    text = (ROOT / d["file"]).read_text(encoding="utf-8")
    meta, body = mdlite.front_matter(text)
    m = re.match(r"^#\s+(.*)\n", body)
    title = m.group(1).strip() if m else d["full"]
    if m:
        body = body[m.end():]
    html, toc = mdlite.convert(body, doc_link)
    try:
        upd = subprocess.run(["git", "log", "-1", "--format=%cs", "--", d["file"]], cwd=ROOT, capture_output=True,
                             text=True).stdout.strip() or "尚未提交"
    except OSError:
        upd = "—"
    if d["key"] == "prd":
        reqs = re.findall(r"^\| R\d+ \|.*$", text, re.M)
        done = sum(1 for r in reqs if r.rstrip(" |").split("|")[-1].strip().startswith("完成"))
        changes = len(re.findall(r"^\| 20\d\d-\d\d-\d\d \|", text, re.M))
        stats = [(len(reqs), "項需求"), (done, "項已完成"), (changes, "筆規格變更")]
    elif d["key"] == "claude":
        rules = re.findall(r"^\d+\.\s", text.split("## 規則", 1)[-1], re.M)
        stats = [(len(rules), "條規則"), (text.count("python src/"), "個執行步驟")]
    else:
        stats = [(len(re.findall(r"^### ", text, re.M)), "個步驟"), (len(re.findall(r"^- ", text.split("## 不能做的事", 1)[-1].split("##")[0], re.M)), "條禁止事項")]
    return {"title": title, "meta": meta, "html": html, "toc": toc, "updated": upd, "stats": stats,
            "lines": text.count("\n") + 1}


def p_docs(info):
    flow = "".join(
        f'<a class="fl" href="{d["page"]}" style="border-top-color:{d["color"]}"><small>第 {i + 1} 步・{d["role"]}</small><b>{d["name"]}</b><span>{d["who"]}</span></a>'
        + '<span class="arr" aria-hidden="true">→</span>' for i, d in enumerate(DOCS))
    flow += '<a class="fl" href="index.html" style="border-top-color:#ffa466"><small>第 4 步・產出</small><b>網站與報告</b><span>球迷、老師、任何想查證的人</span></a>'
    cards = []
    for d in DOCS:
        f = info[d["key"]]
        st = "".join(f'<div><span class="num">{n}</span><small>{t}</small></div>' for n, t in f["stats"])
        toc = "".join(f'<li><a href="{d["page"]}#{sid}">{escape(t)}</a></li>' for lv, sid, t in f["toc"] if lv == 2)
        cards.append(f"""<article class="dc" style="border-top-color:{d['color']}">
<p class="kick" style="color:{d['color']}">{d['role']}</p><h3>{d['full']}</h3><p>{d['what']}</p>
<div class="st">{st}</div>
<p class="sub" style="margin:10px 0 4px">內容</p><ul class="toc">{toc}</ul>
<p class="meta">原始檔 <code>{d['file']}</code>・最後更新 {f['updated']}</p>
<p class="btns"><a class="bt" href="{d['page']}">閱讀網頁版</a><a class="bt ghost" href="{REPO}/blob/main/{d['file']}">GitHub 原始檔</a></p></article>""")
    prd = (ROOT / "PRD.md").read_text(encoding="utf-8")
    pending = [r for r in re.findall(r"^\| (R\d+) \| ([^|]+)\|.*\| ([^|]+) \|$", prd, re.M) if not r[2].strip().startswith("完成")]
    pend = "".join(f"<li><b>{a} {mdlite.inline(b.strip(), doc_link)}</b>{mdlite.inline(c.strip(), doc_link)}</li>" for a, b, c in pending) or "<li>全部完成</li>"
    body = f"""<div class="ph"><h1>專案文件平台</h1>
<p>這個專題的做法不是自己寫程式，而是<b>下規格、定規則、固定流程</b>，再指揮 AI 代理完成。三份文件各管一件事，最後產出這個網站和所有報告。</p></div>
<section class="s"><h2>三份文件怎麼分工</h2><div class="flow">{flow}</div></section>
<section class="s"><h2>三份文件</h2><div class="dcs">{''.join(cards)}</div></section>
<section class="s"><h2>需求改了，三份文件怎麼一起動</h2>
<ol class="steps">
<li><b>先改 PRD。</b>在「規格變更紀錄」寫下改了什麼、為什麼改；需要新功能就加一列需求和驗收標準。</li>
<li><b>CLAUDE.md 定規則。</b>AI 開啟專案時自動讀取，第一條就是「需求以 PRD 為準」；有新的做事規則就加在這裡。</li>
<li><b>Skill 跑流程。</b>對 Claude Code 說「重跑並更新報告」，AI 照 Skill 的 8 個步驟重跑分析、重建網站與 PDF。</li>
<li><b>自動檢查把關。</b>Hook 檢查筆數，<code>check_consistency.py</code> 檢查網站、摘要、簡報、逐字稿的數字和用字一致。</li>
<li><b>人確認後推上 GitHub。</b>網站一兩分鐘內自動更新；人工核對與簽名由人負責，AI 不能代填。</li></ol></section>
<section class="s"><h2>還沒完成的需求</h2><p class="sub">從 PRD 的需求表自動讀出狀態不是「完成」的項目。</p><ul class="lim">{pend}</ul></section>"""
    return page("docs.html", "專案文件", body)


def p_doc(d, f):
    side = "".join(f'<a href="{x["page"]}"{" aria-current=page" if x is d else ""}>{x["full"]}</a>' for x in DOCS)
    toc = "".join(f'<li class="l{lv}"><a href="#{sid}">{escape(t)}</a></li>' for lv, sid, t in f["toc"])
    fm = ""
    if f["meta"]:
        fm = '<dl class="fm">' + "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in f["meta"].items()) + "</dl>"
    i = DOCS.index(d)
    prev = f'<a href="{DOCS[i - 1]["page"]}">← {DOCS[i - 1]["full"]}</a>' if i else '<a href="docs.html">← 專案文件總覽</a>'
    nxt = f'<a href="{DOCS[i + 1]["page"]}">{DOCS[i + 1]["full"]} →</a>' if i + 1 < len(DOCS) else '<a href="index.html">網站與報告 →</a>'
    body = f"""<div class="doc"><aside class="side"><p class="sub" style="margin:0 0 6px"><a href="docs.html">專案文件</a></p>
<nav class="dsw">{side}</nav><p class="sub" style="margin:18px 0 6px">本頁目錄</p><ul class="toc">{toc}</ul></aside>
<article class="md"><p class="kick" style="color:{d['color']}">第 {i + 1} 步・{d['role']}</p><h1>{escape(f['title'])}</h1>
<p class="meta">原始檔 <a href="{REPO}/blob/main/{d['file']}"><code>{d['file']}</code></a>・{f['lines']} 行・最後更新 {f['updated']}・讀者：{d['who']}</p>
{fm}{f['html']}<p class="pn">{prev}{nxt}</p></article></div>"""
    return page(d["page"], d["full"], body, cur="docs.html")


# ---------- pages ----------
def p_analyze(n_all):
    opts = "".join(f'<option value="{k}">{v[0]}</option>' for k, v in list(METRICS.items()) + [("shot_diff", ("射門主客差",))])
    body = f"""<div class="ph"><h1>互動分析</h1><p>自己設定條件，網頁當場計算主場優勢、95% 信賴區間，以及和第一組的差異。可以用內建的五大聯賽 {n_all:,} 場資料，
也可以上傳 football-data.co.uk 格式的 CSV（例如其他聯賽、最新球季）。計算方法和本專題相同；所有資料都在你的瀏覽器裡處理，不會上傳到伺服器。</p>
<p style="margin-top:14px">範例：<button class="ghost" data-ex="ex1">五大聯賽進球差，三個時期</button><button class="ghost" data-ex="ex4">進球差，各聯賽分開看</button>
<button class="ghost" data-ex="ex2">英超黃牌差</button><button class="ghost" data-ex="ex3">自訂：2020 停賽前 vs 復賽後勝率</button></p></div>
<form id="qform" class="ask" autocomplete="off"><label for="q"><b>直接打字問：</b>寫出聯賽、球隊、指標、球季或日期，按「分析」。</label>
<div class="qrow"><input id="q" placeholder="例如：利物浦 空場 主場勝率、英超 黃牌 2019/20 到 2021/22" aria-label="輸入問題"><button type="submit">分析</button></div>
<p class="qex">試試看：<button type="button" class="ghost" data-q="利物浦 主場勝率">利物浦 主場勝率</button><button type="button" class="ghost" data-q="五大聯賽 黃牌 各聯賽分開看">五大聯賽 黃牌 各聯賽分開看</button>
<button type="button" class="ghost" data-q="西甲 進球 2018/19 到 2021/22">西甲 進球 2018/19 到 2021/22</button><button type="button" class="ghost" data-q="英超 勝率 2020-03-13 前後">英超 勝率 2020-03-13 前後</button>
<button type="button" class="ghost" data-q="德甲 犯規 2019-08-01 2020-03-08 2020-05-16 2021-05-22">德甲 犯規 兩個日期區間</button></p>
<p id="qmsg" class="sub" aria-live="polite" style="margin:4px 0 0"></p></form>
<p class="sub" style="margin:18px 0 8px">或用下面的選項細調：</p>
<form id="form" class="tool" autocomplete="off">
<fieldset><legend>1. 資料</legend>
<label><input type="radio" name="src" value="built" checked> 內建五大聯賽</label><label><input type="radio" name="src" value="upload"> 只用上傳的</label><label><input type="radio" name="src" value="both"> 兩者合併</label>
<p class="sub" style="margin:6px 0 8px">目前資料：<b id="nmatch">—</b> 場</p>
<label>上傳 CSV <input type="file" id="file" accept=".csv,text/csv" multiple></label>
<button type="button" class="ghost" id="clearup">清除上傳</button>
<p class="sub" id="upmsg" style="margin:4px 0 0;font-size:14px">可以到 <a href="https://www.football-data.co.uk/data.php">football-data.co.uk</a> 下載任一聯賽、任一球季的 CSV 後上傳。</p></fieldset>
<fieldset><legend>2. 範圍</legend><div id="leagues"></div>
<p style="margin:8px 0 0">球季 <select id="s0" aria-label="起始球季"></select> 至 <select id="s1" aria-label="結束球季"></select></p>
<p style="margin:10px 0 4px">只看這隊的主場比賽（選填）</p><input id="team" list="teams" aria-label="隊名" placeholder="輸入隊名，例如 Liverpool" style="width:100%"><datalist id="teams"></datalist></fieldset>
<fieldset><legend>3. 指標與分組</legend>
<p style="margin:0 0 8px"><select id="metric" aria-label="指標">{opts}</select></p>
<label><input type="radio" name="mode" value="period" checked> 疫情三個時期</label><label><input type="radio" name="mode" value="custom"> 自訂日期區間</label>
<div id="custom" hidden><p class="sub" style="margin:6px 0">第一組是比較基準，其他組都和它比；空白的列會略過。</p><div id="ranges"></div></div>
<p style="margin:8px 0 0"><label><input type="checkbox" id="bylg"> 各聯賽分開看</label></p></fieldset>
<p class="wide" style="margin:0"><button type="submit">分析</button> <span class="sub">改任何條件都會自動重算。</span></p></form>
<section id="out" aria-live="polite"><p class="sub">載入資料中…</p></section>
<section class="s"><h2>怎麼讀結果</h2><ul class="lim">
<li><b>信賴區間</b>範圍越窄越可靠；場數 n 越少，範圍越寬。</li>
<li><b>差的信賴區間</b>不含 0 才說「差異明顯」；含 0 就不能確定有差別。</li>
<li><b>比較基準</b>主場勝率要跟同聯賽的另一期比，不要跟 50% 比，因為約四分之一是和局。</li>
<li><b>不代表因果</b>差異可能來自觀眾以外的改變，例如換人規則、賽程、VAR。</li></ul></section>
<script src="data/matches.js" defer></script>
<script src="analyze.js" defer></script>"""
    return page("analyze.html", "互動分析", body)


def export_data():
    d = pd.read_csv(ROOT / "data" / "matches_with_period.csv")
    per = pd.read_csv(ROOT / "config" / "periods.csv")
    leagues, teams = sorted(d.league.unique()), sorted(set(d.HomeTeam) | set(d.AwayTeam))
    seasons, pcodes = sorted(d.season.unique()), ["pre", "empty", "return", "partial", "excluded"]
    li, ti, si, pi = ({v: i for i, v in enumerate(x)} for x in (leagues, teams, seasons, pcodes))
    rows = [[li[r.league], int(r.Date.replace("-", "")), ti[r.HomeTeam], ti[r.AwayTeam], int(r.FTHG), int(r.FTAG),
             int(r.HS), int(r.AS), int(r.HF), int(r.AF), int(r.HY), int(r.AY), si[r.season], pi[r.period]]
            for r in d.itertuples()]
    data = {"source": "football-data.co.uk", "leagues": leagues, "teams": teams, "seasons": seasons, "pcodes": pcodes,
            "periods": per[["league", "period", "start", "end"]].to_dict(orient="records"), "rows": rows}
    (OUT / "data").mkdir(exist_ok=True)
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (OUT / "data" / "matches.json").write_text(js, encoding="utf-8")
    # same data as a script, so the analysis page also works when opened from disk (file:// blocks fetch)
    (OUT / "data" / "matches.js").write_text(f"window.HA_DATA = {js};\n", encoding="utf-8")
    shutil.copyfile(ROOT / "src" / "analyze_tool.js", OUT / "analyze.js")
    return len(rows)


# ---------- research questions and answers ----------
QUESTIONS = {
    "main": ("主問題", "五大聯賽的主場勝率與主客隊進球差，在疫情前、空場期、觀眾回歸後有沒有差異？", ["home_win", "goal_diff"]),
    "sub": ("子問題", "裁判判罰（黃牌、犯規）的主客差是否也跟著改變？", ["yellow_diff", "foul_diff"]),
}


def diff_ci(t, m, a, b="pre"):
    """Difference period a minus period b for the five-league total, with a 95% CI.
    Same method as the interactive page: proportions use sqrt(p(1-p)/n), means recover se from their CI."""
    tot = t[t.league == TOTAL].set_index("period")

    def se(p):
        x = tot.loc[p]
        if METRICS[m][2] == "pct":
            return (x[m] * (1 - x[m]) / x.n) ** .5
        return (x[m + "_hi"] - x[m + "_lo"]) / (2 * 1.96)
    d = tot.loc[a, m] - tot.loc[b, m]
    e = (se(a) ** 2 + se(b) ** 2) ** .5
    return d, d - 1.96 * e, d + 1.96 * e


def fdiff(kind, d, lo, hi):
    if kind == "pct":
        return f"{sg(d * 100, 1)} 個百分點（{sg(lo * 100, 1)} 至 {sg(hi * 100, 1)}）"
    return f"{sg(d)}（{sg(lo)} 至 {sg(hi)}）"


def verdict(lo, hi):
    return '<b class="yes">差異明顯</b>' if lo > 0 or hi < 0 else '<span class="nd">看不出差別</span>'


def qa_section(t, r):
    tot = t[t.league == TOTAL].set_index("period")
    rg = r[r.league == TOTAL].set_index("outcome")
    out = []
    for key, (label, q, ms) in QUESTIONS.items():
        head = "<tr><th>五大聯賽合計</th>" + "".join(f'<th class="r">{PZH[p]}<br><small>n = {int(tot.n[p]):,}</small></th>' for p in PER) + "</tr>"
        rows, dif = [], []
        for m in ms:
            name, _, kind = METRICS[m]
            rows.append(f"<tr><td>{name}</td>" + "".join(
                f'<td class="r"><b class="num">{fmt(kind, tot.loc[p, m])}</b><br><small>{ci(kind, tot.loc[p, m + "_lo"], tot.loc[p, m + "_hi"])}</small></td>' for p in PER) + "</tr>")
            for a in ("empty", "return"):
                d, lo, hi = diff_ci(t, m, a)
                dif.append(f"<tr><td>{name}</td><td>{PZH[a]} − 疫情前</td><td class=\"r num\">{fdiff(kind, d, lo, hi)}</td><td>{verdict(lo, hi)}</td></tr>")
        e = {m: diff_ci(t, m, "empty") for m in ms}
        rr = {m: diff_ci(t, m, "return") for m in ms}
        sig_e = all(lo > 0 or hi < 0 for _, lo, hi in e.values())
        sig_r = any(lo > 0 or hi < 0 for _, lo, hi in rr.values())
        if key == "main":
            g = rg.loc["goal_diff"]
            ans = ("有。空場期明顯下降" if sig_e else "部分有") + ("，觀眾回來後恢復到跟疫情前看不出差別。" if not sig_r else "，觀眾回來後仍有差別。")
            note = (f"控制每支球隊每一季的實力後，空場期每場進球差仍是 {sg(g.empty_coef)}（{sg(g.empty_lo)} 至 {sg(g.empty_hi)}），"
                    f"觀眾回歸期是 {sg(g.return_coef)}（{sg(g.return_lo)} 至 {sg(g.return_hi)}）。")
        else:
            y = rg.loc["yellow_diff"]
            nlg = int((r[(r.outcome == "yellow_diff") & (r.league != TOTAL)].empty_lo > 0).sum())
            ans = ("有，而且是最一致的變化。主隊原本比較少被判罰，空場時這個優勢消失" if sig_e else "部分有") + ("，觀眾回來後又出現。" if not sig_r else "。")
            note = (f"控制球隊實力後，空場期主隊每場多拿 {y.empty_coef:.2f} 張黃牌（{y.empty_lo:.2f} 至 {y.empty_hi:.2f}）；"
                    f"五個聯賽分開看，有 {nlg} 個的信賴區間不含 0。這可能和裁判受觀眾影響有關，但這是推論：資料只能說明差距消失，不能證明原因。")
        out.append(f"""<div class="qa"><p class="q"><span class="tag">{label}</span>{q}</p>
<p class="a"><b>答：</b>{ans}</p>
<div class="tw"><table class="qt">{head}{''.join(rows)}</table></div>
<div class="tw"><table class="qt"><tr><th>指標</th><th>比較</th><th class="r">差（95% 信賴區間）</th><th>判讀</th></tr>{''.join(dif)}</table></div>
<p class="sub">{note}</p></div>""")
    return ('<section class="s"><h2>研究問題與答案</h2><p class="sub">每格是數值與 95% 信賴區間；差的信賴區間不含 0，才判讀為「差異明顯」。</p>'
            + "".join(out) + "</section>")


def p_index(t, r, v, y, cnt):
    tot = t[t.league == TOTAL].set_index("period")
    g = tot.goal_diff
    drop = 1 - g["empty"] / g["pre"]
    lg = t[t.league != TOTAL].pivot(index="league", columns="period", values="goal_diff")
    ch = (lg["empty"] - lg["pre"]).sort_values()
    most, least = [ZH[x] for x in ch.index[:2]], ZH[ch.index[-1]]
    yl = t[t.league != TOTAL].pivot(index="league", columns="period", values="yellow_diff")
    shrink = int((yl["empty"].abs() < yl["pre"].abs()).sum())
    rg = r[(r.league == TOTAL)].set_index("outcome")
    hero = f"""<div class="hero"><div class="w"><p class="kick">運動情報專題｜歐洲五大聯賽 2017/18–2023/24</p>
<h1>沒有觀眾，<br>主場優勢還在嗎？</h1>
<p>2020 年新冠疫情，歐洲足球聯賽有將近一季空場比賽，形成一個天然實驗。我們用 {sum(cnt.values()):,} 場比賽（扣除過渡期後分析 {int(tot.n.sum()):,} 場），比較疫情前、空場期、觀眾回歸三個時期的主場優勢。</p>
<div class="big"><div><span class="num">{sg(g['pre'])}</span><small>疫情前・每場主客進球差</small></div>
<div class="e"><span class="num">{sg(g['empty'])}</span><small>空場期</small></div>
<div class="r"><span class="num">{sg(g['return'])}</span><small>觀眾回歸</small></div></div>
<p style="margin-top:26px"><a class="cta" href="analyze.html">自己動手分析：選聯賽、球隊、日期，或上傳 CSV →</a></p></div></div>"""
    body = f"""
<section class="s"><h2>一句話結論</h2>
<p class="sub" style="font-size:18px;color:var(--ink)">沒有觀眾，主場優勢還在，但少了 {drop * 100:.0f}%（將近六成）；觀眾回來後幾乎恢復。少掉的那一塊，可能有一部分和裁判判罰有關，但這是推論，資料無法證明原因。</p></section>
{qa_section(t, r)}
<section class="s"><h2>三個發現</h2><div class="cards">
<div class="card"><h3>主場優勢少了將近六成</h3><p>每場主客進球差從 <b class="num">{sg(g['pre'])}</b> 降到 <b class="num">{sg(g['empty'])}</b>；主場勝率從 {pc(tot.home_win['pre'])} 降到 {pc(tot.home_win['empty'])}，回歸後 {pc(tot.home_win['return'])}。</p><p class="more"><a href="results.html">看分期、分聯盟的圖表 →</a></p></div>
<div class="card"><h3>各聯盟不一樣</h3><p>掉最多的是{most[0]}和{most[1]}，變化最小的是{least}。單一聯盟空場期只有 {int(t[(t.league != TOTAL) & (t.period == 'empty')].n.min())}–{int(t[(t.league != TOTAL) & (t.period == 'empty')].n.max())} 場，信賴區間很寬。</p><p class="more"><a href="results.html#goal_diff">看各聯盟比較 →</a></p></div>
<div class="card"><h3>裁判判罰的主客差消失</h3><p>主隊每場少拿的黃牌從 <b class="num">{sg(tot.yellow_diff['pre'])}</b> 變成 <b class="num">{sg(tot.yellow_diff['empty'])}</b>，{shrink} 個聯盟都更接近 0；犯規差也一樣。</p><p class="more"><a href="results.html#yellow_diff">看黃牌與犯規 →</a></p></div>
</div></section>
<section class="s"><h2>會不會只是強隊剛好在客場？</h2>
<p class="sub">把每支球隊每一季的實力固定住後，空場期每場進球差仍減少 <b class="num">{abs(rg.loc['goal_diff', 'empty_coef']):.2f}</b> 球（95% 信賴區間 {sg(rg.loc['goal_diff', 'empty_lo'])} 至 {sg(rg.loc['goal_diff', 'empty_hi'])}），主隊每場多拿 <b class="num">{rg.loc['yellow_diff', 'empty_coef']:.2f}</b> 張黃牌。結果和不控制時幾乎一樣。 <a href="model.html">看迴歸模型 →</a></p></section>
<section class="s"><h2>這些數字可以相信嗎？</h2><div class="cards">
<div class="card" style="border-top-color:var(--ret)"><h3>比分抽查 {int(v.agree.sum())}/{len(v)} 一致</h3><p>每個聯盟隨機抽 10 場，和維基百科比對比數，每場都附連結。</p><p class="more"><a href="verify.html">看查證紀錄 →</a></p></div>
<div class="card" style="border-top-color:var(--ret)"><h3>黃牌抽查 {int((y.match == 'yes').sum())}/{len(y)} 一致</h3><p>空場期每個聯盟抽 1 場，和兩個外部網站比對。</p><p class="more"><a href="verify.html#cards">看黃牌核對 →</a></p></div>
<div class="card" style="border-top-color:var(--ret)"><h3>空場日期都有出處</h3><p>每個聯盟、每個時期的起訖日都附官方或主流媒體的連結。</p><p class="more"><a href="method.html#periods">看時期定義 →</a></p></div>
</div></section>
<section class="s"><h2>讀數字前請注意</h2>{limits()}</section>"""
    return page("index.html", "首頁", body, hero)


def limits():
    return """<ul class="lim">
<li><b>相關不等於因果</b>空場期間還有五人換人制、賽程擠壓，VAR 也陸續引進；觀眾是最大的變化，但不是唯一的變化。</li>
<li><b>單一聯盟樣本小</b>空場期每個聯盟只有 290–470 場，信賴區間很寬；下結論請看五大聯賽合計。</li>
<li><b>空場的定義會影響結果</b>只開放少量觀眾的 380 場已排除；2021 年底巴伐利亞、薩克森兩州的德甲已空場，仍算「觀眾回歸」。</li>
<li><b>查證有範圍</b>比分抽查 50 場、黃牌抽查 5 場，都與外部來源一致，但空場期只占少數；犯規數沒有獨立核對。</li></ul>"""


def p_results(t):
    secs = []
    for m, (name, desc, kind) in METRICS.items():
        sub = t
        lo_all = min(sub[m + "_lo"].min(), 0 if kind != "pct" else sub[m + "_lo"].min())
        hi_all = max(sub[m + "_hi"].max(), 0 if kind != "pct" else sub[m + "_hi"].max())
        pad = (hi_all - lo_all) * .06
        panels = "".join(panel(t, lg, m, kind, lo_all - pad, hi_all + pad) for lg in ORDER)
        rows = []
        for lg in ORDER:
            for p in PER:
                rr = t[(t.league == lg) & (t.period == p)].iloc[0]
                rows.append(f'<tr class="{"e" if p == "empty" else ""}"><td>{ZH[lg]}</td><td>{PZH[p]}</td>'
                            f'<td class="r num">{int(rr.n):,}</td><td class="r num">{fmt(kind, rr[m])}</td>'
                            f'<td class="r">{ci(kind, rr[m + "_lo"], rr[m + "_hi"])}</td></tr>')
        table = ('<details><summary>展開數字表（樣本數與 95% 信賴區間）</summary><div class="tw"><table><tr><th>聯盟</th><th>時期</th>'
                 f'<th class="r">場數 n</th><th class="r">{name}</th><th class="r">95% 信賴區間</th></tr>{"".join(rows)}</table></div></details>')
        secs.append(f'<section class="s" id="{m}"><h2>{name}</h2><p class="sub">{desc}</p>{legend()}'
                    f'<div class="grid3">{panels}</div>{table}</section>')
    trap = """<div class="box"><p><b>統計陷阱：樣本數與比較基準</b></p>
<p>1. 每張小圖標題旁的 n 是場數。空場期單一聯盟只有幾百場，信賴區間（直線）比疫情前長很多；直線跨過虛線，就不能說有差別。</p>
<p>2. 主場勝率的基準是<b>同聯盟疫情前</b>（虛線），不是 50%。約四分之一的比賽是和局，所以就算沒有主場優勢，主場勝率也不會是 50%。</p></div>"""
    body = (f'<div class="ph"><h1>分期、分聯盟結果</h1><p>四個指標，每個都分疫情前、空場期、觀眾回歸三期，五大聯賽合計與五個聯盟各一張圖。'
            f'信賴區間：勝率用 Wilson 法，平均差用常態近似，皆為 95%。</p>{trap}</div>' + "".join(secs))
    return page("results.html", "分期結果", body)


def p_model(r):
    rows = []
    for oc, lab in [("goal_diff", "進球差（球）"), ("yellow_diff", "黃牌差（張）")]:
        for lg in ORDER:
            x = r[(r.outcome == oc) & (r.league == lg)].iloc[0]
            rows.append(f'<tr><td>{lab}</td><td>{ZH[lg]}</td><td class="r num">{int(x.n):,}</td>'
                        f'<td class="r num">{sg(x.raw_empty_minus_pre)}</td><td class="r num">{sg(x.empty_coef)}</td>'
                        f'<td class="r">{sg(x.empty_lo)} 至 {sg(x.empty_hi)}</td>'
                        f'<td class="r num">{sg(x.return_coef)}</td><td class="r">{sg(x.return_lo)} 至 {sg(x.return_hi)}</td></tr>')
    body = f"""<div class="ph"><h1>控制球隊強弱後，空場效果還在嗎？</h1>
<p>延伸挑戰。擔心的是：空場期剛好強隊比較常在客場，讓主場優勢看起來變小。所以我們把每支球隊每一季的實力固定住，再看空場的效果。</p></div>
<section class="s"><h2>空場期的變化（和疫情前相比）</h2>
<p class="sub">實心點＝95% 信賴區間不含 0；空心點＝含 0，不能確定有變化。</p>
<div style="display:grid;gap:32px;max-width:820px">
<figure class="pan all"><figcaption><b>每場主客進球差的變化</b><span>負數＝主場優勢變小</span></figcaption>{forest(r, 'goal_diff', '進球差')}</figure>
<figure class="pan all"><figcaption><b>每場黃牌主客差的變化</b><span>正數＝主隊少拿牌的優勢變小</span></figcaption>{forest(r, 'yellow_diff', '黃牌差')}</figure></div></section>
<section class="s"><h2>模型</h2>
<p class="sub">每場比賽一列，用最小平方法（OLS），標準誤用穩健的 HC1。</p>
<pre>y = 聯盟基準 + b1 × 空場期 + b2 × 觀眾回歸 + 主隊當季實力 − 客隊當季實力 + 誤差</pre>
<p class="sub">y 是每場進球差或黃牌差；b1 就是「同一季、同樣兩隊交手時，空場期比疫情前多或少多少」。每隊每季各估一個實力值，所以升降級或戰力變化不會干擾比較。</p>
<p class="sub">為什麼結果和不控制時幾乎一樣？聯賽是雙循環賽制，每隊和每個對手主客場各踢一次，實力差異本來就大致抵銷。</p>
<div class="tw"><table><tr><th>指標</th><th>聯盟</th><th class="r">n</th><th class="r">原始差</th><th class="r">空場效果 b1</th><th class="r">95% 信賴區間</th><th class="r">回歸效果 b2</th><th class="r">95% 信賴區間</th></tr>{''.join(rows)}</table></div></section>"""
    return page("model.html", "控制球隊強弱", body)


def p_method(t, per, cnt):
    prow = []
    for _, x in per.iterrows():
        chk = escape(str(x.human_checked)) if pd.notna(x.human_checked) and str(x.human_checked).strip() else '<span class="no">待人工核對</span>'
        prow.append(f'<tr class="{"e" if x.period == "empty" else ""}"><td>{ZH[x.league]}</td><td>{PZH[x.period]}</td>'
                    f'<td class="num">{x.start} → {x.end}</td><td><a href="{escape(x.source)}">出處</a></td>'
                    f'<td><small style="white-space:normal">{escape(str(x.note))}</small></td><td>{chk}</td></tr>')
    n = t[t.league == TOTAL].set_index("period").n
    body = f"""<div class="ph"><h1>資料與定義</h1><p>資料從哪裡來、時期怎麼切、指標怎麼算、哪些比賽被排除。</p></div>
<section class="s"><h2>資料來源</h2>
<p class="sub"><a href="https://www.football-data.co.uk/">football-data.co.uk</a> 歷年賽果 CSV：英超、西甲、德甲、義甲、法甲，2017/18–2023/24 共 7 季，含比分、射門、黃紅牌、犯規。下載程式有快取，重跑不會重複下載。</p>
<p class="sub">分析樣本：疫情前 {int(n['pre']):,} 場、空場期 {int(n['empty']):,} 場、觀眾回歸 {int(n['return']):,} 場，合計 {int(n.sum()):,} 場。資料共 {sum(cnt.values()):,} 場，另外排除兩種過渡比賽：只開放少量觀眾的 {cnt.get('partial', 0)} 場，以及停賽前已經空場、但還不在空場期內的 {cnt.get('excluded', 0)} 場（例如 2020 年 3 月 11 日門興對科隆）。</p></section>
<section class="s" id="periods"><h2>時期定義與出處</h2>
<p class="sub">每個聯盟停賽、復賽、開放觀眾的日期都不同，所以分別定義。由 AI 建議定義並附出處，再由人逐列點開核對；最後一欄是人工核對狀態。</p>
<div class="tw"><table class="pt"><tr><th>聯盟</th><th>時期</th><th>起訖日</th><th>出處</th><th>說明</th><th>人工核對</th></tr>{''.join(prow)}</table></div></section>
<section class="s"><h2>指標</h2><div class="tw"><table><tr><th>指標</th><th>算法</th><th>信賴區間</th></tr>
<tr><td>主場勝率</td><td>主隊獲勝場數 ÷ 場數</td><td>Wilson 95%</td></tr>
<tr><td>主客進球差</td><td>每場主隊進球 − 客隊進球，取平均</td><td>常態近似 95%</td></tr>
<tr><td>黃牌主客差</td><td>每場主隊黃牌 − 客隊黃牌，取平均</td><td>常態近似 95%</td></tr>
<tr><td>犯規主客差</td><td>每場主隊犯規 − 客隊犯規，取平均</td><td>常態近似 95%</td></tr></table></div></section>
<section class="s"><h2>自動筆數檢查（Hook）</h2>
<p class="sub">Claude Code 每執行完一個指令，就自動跑 <code>src/check_counts.py</code>：每個聯盟每季場數是否等於隊數 ×（隊數 − 1）（2019/20 法甲提前結束為例外）、有沒有重複比賽、分期後各期場數加總是否等於資料筆數。不符時回傳錯誤，AI 必須停下來處理。</p></section>
<section class="s"><h2>限制</h2>{limits()}</section>"""
    return page("method.html", "資料與定義", body)


def p_verify(v, y):
    vs = v.groupby("league").agg(n=("agree", "size"), ok=("agree", "sum"), emp=("period", lambda s: (s == "empty").sum()))
    srow = "".join(f'<tr><td>{ZH[lg]}</td><td class="r num">{int(x.n)}</td><td class="r num">{int(x.ok)}</td><td class="r num">{int(x.emp)}</td></tr>'
                   for lg, x in vs.loc[[l for l in ORDER[1:]]].iterrows())
    vrow = "".join(
        f'<tr class="{"e" if x.period == "empty" else ""}"><td>{ZH[x.league]}</td><td>{PZH[x.period]}</td><td class="num">{x.date}</td>'
        f'<td>{escape(x.home)} – {escape(x.away)}</td><td class="r num">{x.fd_score}</td><td class="r num">{x.wiki_score}</td>'
        f'<td>{"<span class=ok>一致</span>" if x.agree else "<span class=no>不一致</span>"}</td><td><a href="{escape(x.wiki_url)}">維基百科</a></td></tr>'
        for _, x in v.sort_values(["league", "date"]).iterrows())
    yrow = "".join(
        f'<tr><td>{ZH[x.league]}</td><td class="num">{x.date}</td><td>{escape(x.home)} – {escape(x.away)}</td>'
        f'<td class="r num">{x.our_home_yellow}–{x.our_away_yellow}</td><td class="r num">{x.source_home_yellow}–{x.source_away_yellow}</td>'
        f'<td>{"<span class=ok>一致</span>" if x.match == "yes" else "<span class=no>不一致</span>"}</td>'
        f'<td><a href="{escape(x.source_1)}">來源 1</a>・<a href="{escape(x.source_2)}">來源 2</a></td><td><small style="white-space:normal">{escape(str(x.note))}</small></td></tr>'
        for _, x in y.iterrows())
    body = f"""<div class="ph"><h1>查證紀錄</h1><p>資料是否正確，用獨立來源抽查。每一列都附連結，任何人都可以點開再核對一次。</p></div>
<section class="s"><h2>比分抽查：{int(v.agree.sum())}/{len(v)} 一致</h2>
<p class="sub">每個聯盟隨機抽 10 場，和英文維基百科的賽季賽果表比對比數。注意：其中只有 {int((v.period == 'empty').sum())} 場在空場期；維基百科也可能抄自相同的資料源，不算完全獨立。</p>
<div class="tw" style="max-width:520px"><table><tr><th>聯盟</th><th class="r">抽查</th><th class="r">一致</th><th class="r">其中空場期</th></tr>{srow}</table></div>
<details><summary>展開全部 {len(v)} 場</summary><div class="tw"><table><tr><th>聯盟</th><th>時期</th><th>日期</th><th>比賽</th><th class="r">我們的資料</th><th class="r">維基百科</th><th>結果</th><th>連結</th></tr>{vrow}</table></div></details></section>
<section class="s" id="cards"><h2>黃牌抽查：{int((y.match == 'yes').sum())}/{len(y)} 一致</h2>
<p class="sub">空場期每個聯盟抽 1 場，和兩個外部網站比對主客隊黃牌數（主–客）。有 2 場各網站之間說法不同，以多數為準，說明欄有寫。教練吃的牌不算。</p>
<div class="tw"><table><tr><th>聯盟</th><th>日期</th><th>比賽</th><th class="r">我們的資料</th><th class="r">外部網站</th><th>結果</th><th>來源</th><th>說明</th></tr>{yrow}</table></div></section>
<section class="s"><h2>還沒核對的部分</h2>
<p class="sub">犯規數沒有獨立來源核對；空場期日期的出處雖然都附了連結，人工核對狀態見<a href="method.html#periods">時期定義</a>表的最後一欄。</p></section>"""
    return page("verify.html", "查證紀錄", body)


def p_downloads():
    files = [
        ("../outputs/情報報告簡報.pdf", "情報報告簡報（12 頁 16:9 PDF）", "8 分鐘發表用"),
        ("../outputs/情報報告簡報講稿.md", "情報報告簡報講稿", "每頁講稿、三分鐘版、問答準備"),
        ("../docs/05_情報報告.md", "情報報告（Markdown）", "結論先行、建議、本分析不能回答什麼"),
        ("../docs/04_查證紀錄.md", "查證紀錄（Markdown）", "數量、抽樣、極端值、缺漏四步查證"),
        ("../outputs/summary.html", "一頁情報摘要（網頁版）", "寫給球迷團體看的一頁總結"),
        ("../outputs/summary.pdf", "一頁情報摘要（A4 PDF）", "白底黑字，適合列印"),
        ("../outputs/summary_A4_color.pdf", "一頁情報摘要（A4 彩色 PDF，3 頁）", "和網頁同樣配色"),
        ("../outputs/簡報_橫式.pdf", "6 頁報告簡報（16:9 PDF）", "上台報告用"),
        ("../outputs/口頭報告逐字稿.md", "口頭報告逐字稿", "完整版、三分鐘版、問答準備"),
        ("../outputs/home_advantage_table.csv", "指標表 CSV", "分期、分聯盟，含 n 與 95% 信賴區間"),
        ("../outputs/regression.csv", "迴歸結果 CSV", "控制球隊強弱後的空場效果"),
        ("../outputs/verification_sample.csv", "比分抽查 CSV", "50 場與維基百科比對"),
        ("../outputs/yellow_card_check.csv", "黃牌抽查 CSV", "5 場與外部網站比對"),
        ("../config/periods.csv", "時期定義 CSV", "各聯盟起訖日與出處"),
        ("../PRD.md", "PRD 需求規格書", "研究問題、定義、需求與驗收標準"),
    ]
    lis = []
    for href, name, note in files:
        p = (OUT / href).resolve()
        size = f"{p.stat().st_size / 1024:,.0f} KB" if p.exists() else "檔案不存在"
        lis.append(f'<li><a href="{escape(href)}">{name}</a> <small>{note}・{size}</small></li>')
    body = f"""<div class="ph"><h1>下載與重跑</h1><p>所有報告、資料和程式都公開，任何人都可以重跑一次得到同樣的數字。</p></div>
<section class="s"><h2>報告與資料</h2><ul class="dl">{''.join(lis)}</ul></section>
<section class="s"><h2>自己重跑一次</h2>
<p class="sub">需要 Python 3.12（套件見 <code>requirements.txt</code>）；PDF 步驟需要 Microsoft Edge。從 <a href="{REPO}">GitHub</a> 下載專案後執行：</p>
<pre>pip install -r requirements.txt
python src/run_all.py           # 一行跑完：下載（快取、節流、重試、紀錄）→ 分析 → 查證 → 報告 → 網站 → 檢查
python src/run_all.py --no-pdf  # 沒有 Edge 時略過 PDF</pre>
<p class="sub">原始資料沒有明確的重新散布授權，所以不放在 GitHub；程式會重新下載，並用 <code>data/checksums.csv</code> 的 SHA-256 確認是同一份資料。</p>
<p class="sub">改了 <code>config/periods.csv</code> 的日期，重跑後整個網站的數字和圖會一起更新。</p></section>"""
    return page("downloads.html", "下載與重跑", body)


def main():
    t = pd.read_csv(ROOT / "outputs" / "home_advantage_table.csv")
    r = pd.read_csv(ROOT / "outputs" / "regression.csv")
    v = pd.read_csv(ROOT / "outputs" / "verification_sample.csv", encoding="utf-8-sig")
    y = pd.read_csv(ROOT / "outputs" / "yellow_card_check.csv")
    per = pd.read_csv(ROOT / "config" / "periods.csv")
    cnt = pd.read_csv(ROOT / "data" / "matches_with_period.csv", usecols=["period"]).period.value_counts().to_dict()
    OUT.mkdir(exist_ok=True)
    (OUT / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    n_all = export_data()
    pages = {"index.html": p_index(t, r, v, y, cnt), "analyze.html": p_analyze(n_all), "results.html": p_results(t), "model.html": p_model(r),
             "method.html": p_method(t, per, cnt), "verify.html": p_verify(v, y), "downloads.html": p_downloads()}
    info = {d["key"]: doc_info(d) for d in DOCS}
    pages["docs.html"] = p_docs(info)
    pages.update({d["page"]: p_doc(d, info[d["key"]]) for d in DOCS})
    for name, html in pages.items():
        (OUT / name).write_text(html, encoding="utf-8")
    print(f"wrote {len(pages)} pages to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
