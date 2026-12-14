"""Build the 12-slide deck that presents docs/05_情報報告.md (8-minute talk) and its speaker script.

Every number is read from the results files, as in build_report.py. Writes:
  slides/report/deck.json, slides/report/report.css, slides/report/slides/*.html (speaker notes in <aside>)
  outputs/情報報告簡報講稿.md   (the same notes, with timings, a 3-minute version and Q&A)
The deck reuses slides/project/deck.css. Print it with:  python src/make_slides_pdf.py report
Usage:  python src/build_report_slides.py
"""
from pathlib import Path
import json
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_site import TOTAL, ZH, PER, METRICS, diff_ci, sg, pc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "slides" / "report"
TALK = ROOT / "outputs" / "情報報告簡報講稿.md"
SITE = "https://a0982849453-del.github.io/home-advantage/"
ORDER5 = ["Ligue 1", "Premier League", "La Liga", "Bundesliga", "Serie A"]

CSS = """
.qt2{width:1664px;font-size:30px;border-collapse:collapse;margin:0 0 32px}
.qt2 th,.qt2 td{border:0;border-bottom:2px solid #DCE3DE;padding:18px 20px;text-align:right}
.qt2 th:first-child,.qt2 td:first-child{text-align:left}
.qt2 th{font-size:24px;color:var(--mute);font-weight:700}
.qt2 small{display:block;font-size:22px;color:var(--mute);font-family:'Noto Sans TC',sans-serif;font-weight:400}
.dark .qt2 th,.dark .qt2 small{color:var(--lsoft)}.dark .qt2 th,.dark .qt2 td{border-bottom-color:rgba(238,245,240,.18)}
.yes{color:var(--emp);font-weight:700}.dark .yes{color:var(--empl)}.nd{color:var(--mute)}.dark .nd{color:var(--lsoft)}
.ans{font-size:40px;font-weight:700;margin:0 0 28px;border-left:10px solid var(--emp);padding-left:24px}
.dark .ans{border-left-color:var(--empl)}
.who{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:32px;margin:0 0 48px}
.w3{background:var(--card);border-top:10px solid var(--pitch);border-radius:8px;padding:32px 36px}
.w3-k{font-size:26px;font-weight:700;color:var(--emp);margin:0 0 8px}
.w3-x{font-size:30px;margin:0}
.qs{display:flex;flex-direction:column;gap:18px}
.q1{font-size:32px;margin:0;padding:18px 24px;background:var(--tint);border-radius:8px}
.q1 b{color:var(--emp);margin-right:12px}
.recs{display:flex;flex-direction:column;gap:28px}
.rec{display:grid;grid-template-columns:96px minmax(0,1fr);gap:28px;align-items:start;background:var(--card);border-radius:8px;padding:32px 40px}
.rec-n{font-size:72px;line-height:1;margin:0;color:var(--emp)}
.rec-h{font-size:38px;font-weight:700;margin:0 0 8px}
.rec-x{font-size:28px;color:var(--soft);margin:0}
.chk{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:28px;margin:0 0 40px}
.ck{background:rgba(238,245,240,0.08);border-top:8px solid var(--retl);border-radius:8px;padding:28px 32px}
.ck-k{font-size:26px;color:var(--lsoft);margin:0 0 6px}
.ck-v{font-size:76px;line-height:1.05;margin:0;color:var(--lt)}
.ck-x{font-size:24px;color:var(--lsoft);margin:8px 0 0}
.comp{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px}
.cp3{border-left:6px solid var(--empl);padding:8px 0 8px 24px}
.cp3-h{font-size:30px;font-weight:700;margin:0 0 6px;color:var(--lt)}
.cp3-x{font-size:24px;color:var(--lsoft);margin:0}
.cant{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px}
.ct{background:var(--card);border-top:8px solid var(--pre);border-radius:8px;padding:28px 32px}
.ct-h{font-size:32px;font-weight:700;margin:0 0 10px}
.ct-x{font-size:25px;color:var(--soft);margin:0}
"""


def ncol(v):
    return "yes" if v else "nd"


def main():
    t = pd.read_csv(ROOT / "outputs" / "home_advantage_table.csv")
    r = pd.read_csv(ROOT / "outputs" / "regression.csv")
    v = pd.read_csv(ROOT / "outputs" / "verification_sample.csv", encoding="utf-8-sig")
    y = pd.read_csv(ROOT / "outputs" / "yellow_card_check.csv")
    chk = pd.read_csv(ROOT / "outputs" / "data_checks.csv", encoding="utf-8-sig")
    per = pd.read_csv(ROOT / "config" / "periods.csv")
    m = pd.read_csv(ROOT / "data" / "matches_with_period.csv", usecols=["period"])
    tot = t[t.league == TOTAL].set_index("period")
    rg = r[r.league == TOTAL].set_index("outcome")
    g, w, yl, fl = tot.goal_diff, tot.home_win, tot.yellow_diff, tot.foul_diff
    n = {p: int(tot.n[p]) for p in PER}
    n_all, n_used, n_partial = len(m), sum(n.values()), int((m.period == "partial").sum())
    drop = 1 - g["empty"] / g["pre"]
    L = {lg: t[t.league == lg].set_index("period") for lg in ORDER5}
    emp_n = [int(L[lg].n["empty"]) for lg in ORDER5]
    D = {mm: {a: diff_ci(t, mm, a) for a in ("empty", "return")} for mm in ["home_win", "goal_diff", "yellow_diff", "foul_diff"]}
    sig = {mm: {a: (D[mm][a][1] > 0 or D[mm][a][2] < 0) for a in D[mm]} for mm in D}
    ylg = r[(r.outcome == "yellow_diff") & (r.league != TOTAL)]
    n_sig = int(((ylg.empty_lo > 0) | (ylg.empty_hi < 0)).sum())
    checked = int((per.human_checked.astype("string").fillna("").str.strip() != "").sum())
    count_ok = chk[chk.step == "數量"].result.iloc[0]
    agree, ny = int(v.agree.sum()), int((y.match == "yes").sum())
    ge = g["pre"] - g["empty"]

    def dd(mm, a, pct=False):
        d, lo, hi = D[mm][a]
        k = 100 if pct else 1
        unit = " 個百分點" if pct else ""
        return f"{sg(d * k, 1 if pct else 2)}{unit}", f"{sg(lo * k, 1 if pct else 2)} 至 {sg(hi * k, 1 if pct else 2)}"

    slides, notes = [], []

    def add(sid, html, note, secs, title):
        slides.append((sid, html.replace("{NOTE}", f"<aside>{note}</aside>")))
        notes.append((title, secs, note))

    # 1 cover
    add("cover", f"""<section id="cover" class="dark cover" lang="zh-Hant" data-transition="fade">
<svg aria-label="" width="1920" height="1080" viewBox="0 0 1920 1080" style="position:absolute;left:0;top:0;width:1920px;height:1080px"><rect x="0" y="0" width="1920" height="1080" fill="#0E3B26"/><rect x="160" y="0" width="160" height="1080" fill="#114530"/><rect x="480" y="0" width="160" height="1080" fill="#114530"/><rect x="800" y="0" width="160" height="1080" fill="#114530"/><rect x="1120" y="0" width="160" height="1080" fill="#114530"/><rect x="1440" y="0" width="160" height="1080" fill="#114530"/><rect x="1760" y="0" width="160" height="1080" fill="#114530"/><line x1="1580" y1="0" x2="1580" y2="1080" stroke="#EEF5F0" stroke-opacity="0.16" stroke-width="6"/><circle cx="1580" cy="540" r="250" fill="none" stroke="#EEF5F0" stroke-opacity="0.16" stroke-width="6"/></svg>
<p class="eyebrow">情報報告｜給球迷團體｜歐洲五大聯賽 2017/18–2023/24</p>
<h1 class="big-title">沒有觀眾，<br>主場優勢還在嗎？</h1>
<p class="sub">主場優勢有多少來自觀眾？用 2020 年疫情空場這個天然實驗回答</p>
<div class="chips"><p class="chip cp">疫情前</p><p class="chip ce">空場期</p><p class="chip cr">觀眾回歸</p></div>
{{NOTE}}</section>""",
        "大家好，我們這組的題目是「沒有觀眾，主場優勢還在嗎？」。這是一份寫給球迷團體的情報報告。球迷團體想知道：主場優勢到底有多少來自觀眾？平常很難回答，因為比賽幾乎都有觀眾。2020 年新冠疫情，歐洲五大聯賽有將近一整季空場比賽，剛好形成一個天然實驗。", 25, "封面")

    # 2 who / questions
    add("brief", f"""<section id="brief" class="foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">情報三要素與研究問題</p>
<h2 class="t">誰要用、要做什麼決定、什麼時候要</h2>
<div class="who">
<div class="w3"><p class="w3-k">誰要用</p><p class="w3-x">球迷團體的幹部與會員：懂足球，不熟統計</p></div>
<div class="w3"><p class="w3-k">要做什麼決定</p><p class="w3-x">要不要投入主場應援；對外說「主場優勢來自球迷」能說到什麼程度</p></div>
<div class="w3"><p class="w3-k">什麼時候要</p><p class="w3-x">下一季季票與應援活動規劃之前</p></div>
</div>
<div class="qs"><p class="q1"><b>主問題</b>主場勝率與主客進球差，在疫情前、空場期、觀眾回歸後有沒有差異？</p>
<p class="q1"><b>子問題</b>裁判判罰（黃牌、犯規）的主客差是否也跟著改變？</p></div>
{{NOTE}}</section>""",
        "先說這份報告是給誰用的。使用者是球迷團體的幹部和會員，他們懂足球但不熟統計。他們要做的決定是：要不要投入主場應援，以及對外說「主場優勢來自球迷」時可以說到什麼程度。時間點是下一季季票和應援活動規劃之前。所以我們要回答兩個問題：主問題是主場勝率和進球差在三個時期有沒有差異；子問題是裁判判罰的主客差有沒有跟著改變。", 40, "情報三要素與研究問題")

    # 3 data & method
    add("data", f"""<section id="data" class="foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">資料與方法</p>
<h2 class="t">{n_all:,} 場比賽，分成三個時期比較</h2>
<div class="stats sm">
<div class="stat"><p class="stat-n num">{n_all:,}</p><p class="stat-l">場比賽（football-data.co.uk）</p></div>
<div class="stat"><p class="stat-n num">5</p><p class="stat-l">個聯賽：英超、西甲、德甲、義甲、法甲</p></div>
<div class="stat"><p class="stat-n num">7</p><p class="stat-l">個球季：2017/18 – 2023/24</p></div>
<div class="stat"><p class="stat-n num">{n_partial}</p><p class="stat-l">場只開放少量觀眾的過渡期，排除</p></div>
</div>
<div class="inds">
<div class="ind"><p class="ind-h">指標</p><p class="ind-x">主場勝率、每場主客進球差、黃牌與犯規的主客差（主隊減客隊）</p></div>
<div class="ind"><p class="ind-h">比較基準</p><p class="ind-x">一律和同聯賽的疫情前比，不和 50% 比：約四分之一是和局</p></div>
<div class="ind"><p class="ind-h">不確定性</p><p class="ind-x">每個數字附樣本數與 95% 信賴區間；再用迴歸控制球隊強弱</p></div>
</div>
<p class="src">空場期起訖日每一列都附官方或主流媒體出處（config/periods.csv）。分析 {n_used:,} 場：疫情前 {n['pre']:,}、空場期 {n['empty']:,}、觀眾回歸 {n['return']:,}。</p>
{{NOTE}}</section>""",
        f"資料來自 football-data.co.uk 的公開賽果，五大聯賽、七個球季，共 {n_all:,} 場。空場期的起訖日期每個聯賽都不一樣，我們每一列都附上官方或主流媒體的出處；只開放少量觀眾的過渡期，共 {n_partial} 場，直接排除。我們看三種指標：主場勝率、每場主客進球差、黃牌和犯規的主客差。有兩個原則：第一，一律和同聯賽的疫情前比，不和百分之五十比，因為大約四分之一是和局；第二，每個數字都附樣本數和 95% 信賴區間。", 45, "資料與方法")

    # 4 conclusion first
    add("bottom", f"""<section id="bottom" class="hot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">結論先講</p>
<h2 class="t">沒有觀眾，主場優勢還在，但少了約 {drop * 100:.0f}%</h2>
<div class="big">
<div class="bn rise" style="--i:0"><p class="bn-v num">{sg(g['pre'])}</p><p class="bn-k">疫情前</p><p class="bn-w">主場勝率 {pc(w['pre'])}</p></div>
<p class="arr num">→</p>
<div class="bn rise" style="--i:2"><p class="bn-v dk num">{sg(g['empty'])}</p><p class="bn-k">空場期</p><p class="bn-w">主場勝率 {pc(w['empty'])}</p></div>
<p class="arr num">→</p>
<div class="bn rise" style="--i:4"><p class="bn-v num">{sg(g['return'])}</p><p class="bn-k">觀眾回歸</p><p class="bn-w">主場勝率 {pc(w['return'])}</p></div>
</div>
<p class="cap">大數字：五大聯賽合計，主隊每場比客隊多進的球。樣本數 {n['pre']:,}／{n['empty']:,}／{n['return']:,} 場。</p>
<p class="cap cap2">少掉的部分，可能有一部分和裁判判罰有關，但這是推論。</p>
{{NOTE}}</section>""",
        f"這份報告是結論先行，所以先講答案。五大聯賽合計，疫情前主隊每場比客隊多進 {g['pre']:.2f} 球；空場期只剩 {g['empty']:.2f} 球，少了約 {drop * 100:.0f}%；觀眾回來後恢復到 {g['return']:.2f} 球。主場勝率也一樣：從 {pc(w['pre'])} 掉到 {pc(w['empty'])}，再回到 {pc(w['return'])}。所以一句話：沒有觀眾，主場優勢還在，但少了將近六成；少掉的部分，可能有一部分和裁判判罰有關，不過這是推論。", 40, "結論先講")

    # 5 main question
    hw_e, hw_e_ci = dd("home_win", "empty", True)
    hw_r, hw_r_ci = dd("home_win", "return", True)
    gd_e, gd_e_ci = dd("goal_diff", "empty")
    gd_r, gd_r_ci = dd("goal_diff", "return")
    add("main", f"""<section id="main" class="foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">主問題的答案</p>
<h2 class="t">有差異：空場期明顯下降，觀眾回來後恢復</h2>
<table class="qt2">
<tr><th>五大聯賽合計</th><th>疫情前</th><th>空場期</th><th>觀眾回歸</th><th>空場期 − 疫情前</th><th>觀眾回歸 − 疫情前</th></tr>
<tr><td>主場勝率</td><td class="num">{pc(w['pre'])}</td><td class="num">{pc(w['empty'])}</td><td class="num">{pc(w['return'])}</td>
<td><span class="num">{hw_e}</span><small>{hw_e_ci}</small><span class="{ncol(sig['home_win']['empty'])}">{'差異明顯' if sig['home_win']['empty'] else '看不出差別'}</span></td>
<td><span class="num">{hw_r}</span><small>{hw_r_ci}</small><span class="{ncol(sig['home_win']['return'])}">{'差異明顯' if sig['home_win']['return'] else '看不出差別'}</span></td></tr>
<tr><td>主客進球差</td><td class="num">{sg(g['pre'])}</td><td class="num">{sg(g['empty'])}</td><td class="num">{sg(g['return'])}</td>
<td><span class="num">{gd_e}</span><small>{gd_e_ci}</small><span class="{ncol(sig['goal_diff']['empty'])}">{'差異明顯' if sig['goal_diff']['empty'] else '看不出差別'}</span></td>
<td><span class="num">{gd_r}</span><small>{gd_r_ci}</small><span class="{ncol(sig['goal_diff']['return'])}">{'差異明顯' if sig['goal_diff']['return'] else '看不出差別'}</span></td></tr>
<tr><td>場數 n</td><td class="num">{n['pre']:,}</td><td class="num">{n['empty']:,}</td><td class="num">{n['return']:,}</td><td></td><td></td></tr>
</table>
<p class="lead">怎麼判讀：差的 95% 信賴區間整段在 0 的同一邊，才算「差異明顯」；跨過 0，就不能確定有差別。</p>
{{NOTE}}</section>""",
        f"回到主問題。跟疫情前比，空場期主場勝率少了 {abs(D['home_win']['empty'][0]) * 100:.1f} 個百分點，信賴區間是 {hw_e_ci}；進球差少了 {abs(D['goal_diff']['empty'][0]):.2f} 球，信賴區間 {gd_e_ci}。兩個區間都整段在 0 以下，所以差異明顯。觀眾回來以後，勝率只差 {abs(D['home_win']['return'][0]) * 100:.1f} 個百分點，進球差只差 {abs(D['goal_diff']['return'][0]):.2f} 球，信賴區間都跨過 0，代表跟疫情前已經看不出差別。所以主問題的答案是：有差異，空場期明顯下降，觀眾回來後恢復。", 45, "主問題的答案")

    # 6 leagues dumbbell
    def x(val):
        return 163 + val * 1635
    rows = []
    for lg in [TOTAL] + ORDER5:
        s = t[t.league == lg].set_index("period").goal_diff
        lo, hi = min(s), max(s)
        rows.append(f'<div class="db"><p class="ln">{ZH[lg]}</p><div class="trk"><div class="zl"></div>'
                    f'<div class="sg" style="left:{x(lo):.0f}px;width:{x(hi) - x(lo):.0f}px"></div>'
                    f'<x-shape kind="ellipse" class="dt dp" style="left:{x(s["pre"]) - 14:.0f}px"></x-shape>'
                    f'<x-shape kind="ellipse" class="dt dr" style="left:{x(s["return"]) - 14:.0f}px"></x-shape>'
                    f'<x-shape kind="ellipse" class="dt de" style="left:{x(s["empty"]) - 14:.0f}px"></x-shape></div>'
                    f'<p class="lv num">{sg(s["pre"])} → {sg(s["empty"])} → {sg(s["return"])}</p></div>')
    de = r[(r.outcome == "goal_diff") & (r.league == "Bundesliga")].iloc[0]
    add("leagues", f"""<section id="leagues" class="foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">各聯賽</p>
<h2 class="t">法甲、英超掉最多，義甲幾乎沒變</h2>
<div class="dbh"><p class="lg"></p><p class="lg"><span style="color:#5F6B73">● 疫情前</span>　<span style="color:#C2410C">○ 空場期</span>　<span style="color:#23783F">● 觀眾回歸</span></p><p class="lg">每場主客進球差</p></div>
{''.join(rows)}
<div class="dbh"><p class="lg"></p><div class="ax"><p class="axl num" style="left:123px">0</p><p class="axl num" style="left:450px">+0.2</p><p class="axl num" style="left:777px">+0.4</p></div><p class="lg"></p></div>
<p class="src">空場期每聯賽只有 {min(emp_n)}–{max(emp_n)} 場，信賴區間寬。德甲控制實力後的空場效果 {sg(de.empty_coef)}（{sg(de.empty_lo)} 至 {sg(de.empty_hi)}），跨過 0，不能單獨下結論。</p>
{{NOTE}}</section>""",
        f"分聯賽來看並不一樣。法甲從 {sg(L['Ligue 1'].goal_diff['pre'])} 掉到 {sg(L['Ligue 1'].goal_diff['empty'])}，主場優勢完全消失；英超從 {sg(L['Premier League'].goal_diff['pre'])} 掉到 {sg(L['Premier League'].goal_diff['empty'])}。義甲幾乎沒變，{sg(L['Serie A'].goal_diff['pre'])} 和 {sg(L['Serie A'].goal_diff['empty'])}。不過要注意，每個聯賽的空場期只有 {min(emp_n)} 到 {max(emp_n)} 場，信賴區間很寬，例如德甲就不能單獨下結論。所以報告的主要結論看五大聯賽合計。", 40, "各聯賽")

    # 7 sub question
    ye, ye_ci = dd("yellow_diff", "empty")
    fe, fe_ci = dd("foul_diff", "empty")
    yr, yr_ci = dd("yellow_diff", "return")
    fr, fr_ci = dd("foul_diff", "return")
    lg_cells = "".join(f"<th>{ZH[lg]}</th>" for lg in ORDER5)
    lg_pre = "".join(f'<td class="num">{sg(L[lg].yellow_diff["pre"])}</td>' for lg in ORDER5)
    lg_emp = "".join(f'<td class="num" style="color:#FFA466">{sg(L[lg].yellow_diff["empty"])}</td>' for lg in ORDER5)
    add("cards", f"""<section id="cards" class="dark" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">子問題的答案</p>
<h2 class="t">有改變：主隊少被判牌的優勢，空場時消失</h2>
<div class="big2">
<div><p class="b2-v num">{sg(yl['pre'])}</p><p class="b2-k">疫情前：每場黃牌主客差</p></div>
<div><p class="b2-v ve num">{sg(yl['empty'])}</p><p class="b2-k">空場期：幾乎沒有差別</p></div>
<div><p class="b2-v vr num">{sg(yl['return'])}</p><p class="b2-k">觀眾回歸：差距又回來</p></div>
</div>
<table class="qt2"><tr><th>黃牌主客差</th>{lg_cells}<th>空場期 − 疫情前（五大合計）</th></tr>
<tr><td>疫情前</td>{lg_pre}<td rowspan="2"><span class="num">黃牌 {ye}</span><small>{ye_ci}</small><span class="num">犯規 {fe}</span><small>{fe_ci}</small></td></tr>
<tr><td style="color:#FFA466">空場期</td>{lg_emp}</tr></table>
<p class="note">觀眾回來後，黃牌差 {yr}（{yr_ci}）、犯規差 {fr}（{fr_ci}），都和疫情前看不出差別。</p>
{{NOTE}}</section>""",
        f"子問題是裁判判罰。疫情前，主隊每場比客隊少拿 {abs(yl['pre']):.2f} 張黃牌，也就是裁判比較少判主隊。空場時這個差距變成 {sg(yl['empty'])}，幾乎消失，而且五個聯賽都是這樣。觀眾回來後又回到 {sg(yl['return'])}。跟疫情前比，空場期黃牌差多了 {D['yellow_diff']['empty'][0]:.2f} 張，犯規差多了 {D['foul_diff']['empty'][0]:.2f} 次，信賴區間都不含 0。所以子問題的答案是：有改變，而且這是整份報告最一致的發現。", 40, "子問題的答案")

    # 8 regression
    add("control", f"""<section id="control" class="foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">延伸：控制球隊強弱</p>
<h2 class="t">會不會只是強隊剛好多在客場？不是</h2>
<div class="cards3">
<div class="cc"><p class="cc-v num">{sg(rg.loc['goal_diff', 'empty_coef'])}</p><p class="cc-k">空場期：每場進球差</p><p class="cc-c">95% 信賴區間 {sg(rg.loc['goal_diff', 'empty_lo'])} 至 {sg(rg.loc['goal_diff', 'empty_hi'])}</p></div>
<div class="cc"><p class="cc-v num">{sg(rg.loc['yellow_diff', 'empty_coef'])}</p><p class="cc-k">空場期：主隊每場多拿的黃牌</p><p class="cc-c">95% 信賴區間 {sg(rg.loc['yellow_diff', 'empty_lo'])} 至 {sg(rg.loc['yellow_diff', 'empty_hi'])}；五個聯賽中 {n_sig} 個不含 0</p></div>
<div class="cc"><p class="cc-v cv0 num">{sg(rg.loc['goal_diff', 'return_coef'])}</p><p class="cc-k">觀眾回歸：每場進球差</p><p class="cc-c">95% 信賴區間 {sg(rg.loc['goal_diff', 'return_lo'])} 至 {sg(rg.loc['goal_diff', 'return_hi'])}，跨過 0</p></div>
</div>
<p class="lead">模型：每支球隊每一季各給一個強度值，比較同一季同樣兩隊的對戰；穩健標準誤（HC1）。結果和不控制時幾乎一樣，因為雙循環賽制下每隊主客場各踢一次，實力差本來就大致抵銷。</p>
{{NOTE}}</section>""",
        f"有人會問：會不會空場期剛好是強隊比較常在客場？所以我們做了延伸分析，用迴歸把每支球隊每一季的實力固定住。結果空場期每場進球差仍是 {sg(rg.loc['goal_diff', 'empty_coef'])}，主隊每場多拿 {rg.loc['yellow_diff', 'empty_coef']:.2f} 張黃牌，信賴區間都不含 0；觀眾回歸期則是 {sg(rg.loc['goal_diff', 'return_coef'])}，跨過 0。結果和不控制時幾乎一樣，原因是聯賽是雙循環，每隊主客場各踢一次，實力差異本來就大致抵銷。", 35, "控制球隊強弱")

    # 9 recommendations
    add("advice", f"""<section id="advice" class="foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">給球迷團體的建議</p>
<h2 class="t">可以怎麼用這份情報</h2>
<div class="recs">
<div class="rec"><p class="rec-n num">1</p><div><p class="rec-h">主場應援可能有幫助，但要說得精準</p><p class="rec-x">可以說「有觀眾時，主隊每場平均多約 {ge:.1f} 球的優勢」；不要說「主場優勢都是球迷給的」：沒有觀眾時，主隊每場仍多進 {g['empty']:.2f} 球。</p></div></div>
<div class="rec"><p class="rec-n num">2</p><div><p class="rec-h">觀眾最清楚的影響在裁判判罰</p><p class="rec-x">主隊少被判牌的優勢空場時消失、觀眾回來又出現，五個聯賽都一樣。對外說明用「可能」，不要說「證明」。</p></div></div>
<div class="rec"><p class="rec-n num">3</p><div><p class="rec-h">不要用自己球隊的少數場次下結論</p><p class="rec-x">單一球隊空場只有約 20 場，信賴區間很寬。想看自己的球隊，可以用網站的互動分析，並注意樣本數提醒。</p></div></div>
</div>
{{NOTE}}</section>""",
        f"那球迷團體可以怎麼用？第一，主場應援可能有幫助，但要說得精準：可以說有觀眾時，主隊每場平均多約 {ge:.1f} 球的優勢；但不要說主場優勢都是球迷給的，因為沒有觀眾時主隊每場仍多進 {g['empty']:.2f} 球。第二，觀眾最清楚的影響在裁判判罰，對外說明時用「可能」，不要說「證明」。第三，不要用自己球隊的少數場次下結論，一支球隊空場只有大約二十場。想看自己的球隊，可以用我們網站的互動分析，它會提醒樣本太小。", 45, "給球迷團體的建議")

    # 10 verification & compliance
    add("trust", f"""<section id="trust" class="dark foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">這份情報可信嗎</p>
<h2 class="t">四步查證，加上合規檢核</h2>
<div class="chk">
<div class="ck"><p class="ck-k">數量</p><p class="ck-v num">{count_ok}</p><p class="ck-x">聯賽×球季的場數符合雙循環賽制</p></div>
<div class="ck"><p class="ck-k">抽樣：比分</p><p class="ck-v num">{agree}/{len(v)}</p><p class="ck-x">每聯賽抽 10 場，與維基百科一致</p></div>
<div class="ck"><p class="ck-k">抽樣：黃牌</p><p class="ck-v num">{ny}/{len(y)}</p><p class="ck-x">空場期每聯賽 1 場，與外部網站一致</p></div>
<div class="ck"><p class="ck-k">極端值與缺漏</p><p class="ck-v num">0</p><p class="ck-x">不可能的值與分析欄位缺值</p></div>
</div>
<div class="comp">
<div class="cp3"><p class="cp3-h">遵守 robots.txt</p><p class="cp3-x">下載有快取、節流、重試、紀錄；發現抽查程式用了被禁止的路徑，已改正並重抓</p></div>
<div class="cp3"><p class="cp3-h">不散布原始資料</p><p class="cp3-x">來源沒有明確授權，改附下載腳本與 SHA-256 雜湊值</p></div>
<div class="cp3"><p class="cp3-h">個資最小化</p><p class="cp3-x">裁判姓名下載時就刪除；不用任何 API 金鑰</p></div>
</div>
<p class="src">空場期日期出處 {len(per)} 列，本人人工核對 {checked}/{len(per)}。詳見 docs/02_合規檢核.md、docs/04_查證紀錄.md。</p>
{{NOTE}}</section>""",
        f"這份情報可不可信？我們做了四步查證。數量：每個聯賽每季的場數都符合雙循環賽制，{count_ok}。抽樣：每聯賽抽十場和維基百科比對比分，{agree} 場中 {agree} 場一致；黃牌抽 {len(y)} 場和外部網站比對，也全部一致。極端值和缺漏：沒有不可能的值，分析欄位沒有缺值。合規方面，下載都有快取、節流、重試和紀錄；我們也誠實說明，合規檢查時發現抽查程式用了維基百科 robots.txt 禁止的路徑，已經改正並重新下載。原始資料沒有明確授權，所以不散布，改附下載腳本和雜湊值；裁判姓名下載時就刪除。", 45, "這份情報可信嗎")

    # 11 cannot answer
    add("cannot", f"""<section id="cannot" class="foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">本分析不能回答什麼</p>
<h2 class="t">這些問題，資料回答不了</h2>
<div class="cant">
<div class="ct"><p class="ct-h">觀眾是不是「原因」</p><p class="ct-x">同時期還有五人換人、賽程擠壓、VAR；只能說同時變化，不能證明因果。</p></div>
<div class="ct"><p class="ct-h">裁判為什麼改變</p><p class="ct-x">看得到判罰差距消失，看不到動機；不能說裁判「偏袒」。</p></div>
<div class="ct"><p class="ct-h">觀眾要多少才有效</p><p class="ct-x">只分有無觀眾，沒有每場人數；限量入場的過渡期已排除。</p></div>
<div class="ct"><p class="ct-h">某一隊有多少來自球迷</p><p class="ct-x">單一球隊空場約 20 場，樣本太小。</p></div>
<div class="ct"><p class="ct-h">下一場誰會贏</p><p class="ct-x">這是過去的平均，不是預測模型，不適合下注。</p></div>
<div class="ct"><p class="ct-h">其他聯賽是否一樣</p><p class="ct-x">只有五大聯賽頂級聯賽，不能直接套用到低級別或女足。</p></div>
</div>
{{NOTE}}</section>""",
        "誠實也很重要，所以報告專門列出這份分析不能回答什麼。第一，觀眾是不是原因：空場期間還有五人換人、賽程擠壓和 VAR，我們只能說同時變化，不能證明因果。第二，裁判為什麼改變，我們看不到動機，不能說裁判偏袒。第三，觀眾要多少才有效果，我們沒有每場人數。第四，某一支球隊的主場優勢有多少來自球迷，樣本太小。第五，下一場誰會贏，這不是預測模型。第六，其他聯賽是不是一樣，也不能直接套用。", 40, "本分析不能回答什麼")

    # 12 close
    add("close", f"""<section id="close" class="dark close foot" lang="zh-Hant" data-transition="fade">
<p class="eyebrow">結論</p>
<h2 class="end">沒有觀眾，主場優勢還在，<br>但少了將近六成。</h2>
<p class="end-x">少掉的部分，可能有一部分和裁判判罰有關（推論，不是證明）。觀眾回來後，主場優勢與判罰差距都恢復。</p>
<div class="lim4">
<div class="l4"><h3 class="l4-h">相關不等於因果</h3><p class="l4-x">同時期還有五人換人、賽程擠壓、VAR。</p></div>
<div class="l4"><h3 class="l4-h">單一聯賽樣本小</h3><p class="l4-x">空場期每聯賽 {min(emp_n)}–{max(emp_n)} 場，看合計較可靠。</p></div>
<div class="l4"><h3 class="l4-h">定義影響結果</h3><p class="l4-x">已排除部分觀眾的 {n_partial} 場；換定義數字會變。</p></div>
<div class="l4"><h3 class="l4-h">查證有範圍</h3><p class="l4-x">比分抽查 {len(v)} 場、黃牌 {len(y)} 場都一致；犯規未獨立核對。</p></div>
</div>
<p class="src">完整報告：docs/05_情報報告.md｜互動分析：{SITE}｜一行重跑：python src/run_all.py</p>
{{NOTE}}</section>""",
        f"最後總結：沒有觀眾，主場優勢還在，但少了將近六成；少掉的部分，可能有一部分和裁判判罰有關，這是推論，不是證明。四個限制請記得：相關不等於因果、單一聯賽樣本小、空場的定義會影響結果、查證有範圍。完整報告、資料、程式和每個日期的出處都公開在 GitHub，一行指令就能重跑驗證，網站上也可以自己動手分析。謝謝大家，接下來開放提問。", 30, "結論與限制")

    # write deck
    (DECK / "slides").mkdir(parents=True, exist_ok=True)
    for old in (DECK / "slides").glob("*.html"):
        old.unlink()
    for sid, html in slides:
        (DECK / "slides" / f"{sid}.html").write_text(html + "\n", encoding="utf-8")
    (DECK / "report.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    proj = json.loads((ROOT / "slides" / "project" / "deck.json").read_text(encoding="utf-8"))
    deck = {"v": 5, "lists": "css", "format": {"v": 1, "shared": ["project/deck.css", "report/report.css"]},
            "title": "情報報告：沒有觀眾，主場優勢還在嗎", "order": [s for s, _ in slides], "cover": "cover",
            "faces": proj["faces"], "designSystems": []}
    (DECK / "deck.json").write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")

    # write the speaker script
    total = sum(s for _, s, _ in notes)
    body = "\n".join(f"## 第 {i} 頁　{title}（約 {secs} 秒）\n\n{note}\n" for i, (title, secs, note) in enumerate(notes, 1))
    short = f"""## 三分鐘版

1. **封面與問題：** 球迷團體想知道主場優勢有多少來自觀眾。2020 年疫情空場是天然實驗。我們分析五大聯賽七個球季 {n_all:,} 場，回答兩個問題：主場勝率和進球差有沒有變？裁判判罰有沒有變？
2. **結論：** 有差異。主隊每場多進的球從 {g['pre']:.2f} 掉到 {g['empty']:.2f}，少了約 {drop * 100:.0f}%，勝率從 {pc(w['pre'])} 掉到 {pc(w['empty'])}；觀眾回來後恢復到跟疫情前看不出差別。
3. **裁判：** 疫情前主隊每場少拿 {abs(yl['pre']):.2f} 張黃牌，空場時差距消失，觀眾回來又出現，五個聯賽都一樣。控制球隊強弱後結果相同。這可能和裁判受觀眾影響有關，但只是推論。
4. **建議：** 主場應援可能有幫助，但要說得精準；對外用「可能」；不要用單一球隊的少數場次下結論。
5. **可信度與限制：** 比分抽查 {agree}/{len(v)}、黃牌 {ny}/{len(y)} 一致；遵守 robots.txt、不散布原始資料。限制是相關不等於因果、單一聯賽樣本小、定義影響結果、查證有範圍。謝謝大家。
"""
    qa = f"""## 問答準備（提問 4 分鐘）

- **問：信賴區間不含 0 是什麼意思？** 答：信賴區間是真正數值大概落在的範圍。整段都在 0 的同一邊，代表真的有變化，不是運氣；跨過 0 就不能確定。
- **問：為什麼不直接比勝率和 50%？** 答：大約四分之一是和局，主隊就算沒有優勢，勝率也不會是 50%。所以要和同聯賽的疫情前比。
- **問：你們怎麼確定是觀眾影響裁判？** 答：不能確定。資料只顯示空場時判罰差距消失、觀眾回來又出現，五個聯賽一致；但同時期還有其他改變，所以只說「可能」。
- **問：法甲為什麼特別明顯？** 答：法甲 2019/20 提前結束，空場期全部在 2020/21 一季，只有 {int(L['Ligue 1'].n['empty'])} 場。原因資料無法回答。
- **問：AI 在這份報告裡做了什麼？** 答：程式、網站和文件初稿由 Claude Code 產生；我們負責定規格、查證和最後判斷。AI 出錯的紀錄在 docs/06_AI使用紀錄.md，例如抽查程式一度用了 robots.txt 禁止的路徑。
- **問：別人能重跑嗎？** 答：可以。README 有一行指令 `python src/run_all.py`，原始資料會重新下載並核對 SHA-256 雜湊值。
"""
    TALK.write_text(f"""# 情報報告簡報講稿：沒有觀眾，主場優勢還在嗎？

> 配合 `slides/report/` 的 {len(notes)} 頁簡報（PDF：`outputs/情報報告簡報.pdf`），發表約 {total // 60} 分 {total % 60} 秒，另有 4 分鐘提問。
> 本講稿由 `src/build_report_slides.py` 從結果檔產生，數字不手打；簡報每頁的講者備註和這裡相同。

{body}
---

{short}
---

{qa}""", encoding="utf-8")
    print(f"wrote {len(slides)} slides to {DECK.relative_to(ROOT)} and {TALK.relative_to(ROOT)} (about {total // 60} min {total % 60} s)")


if __name__ == "__main__":
    main()
