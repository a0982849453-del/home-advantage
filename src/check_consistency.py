"""Check that the hand-written reports still agree with the results files and with each other.

1. Key numbers in outputs/summary.md and the slides (slides/project/slides/*.html) match
   outputs/home_advantage_table.csv and outputs/regression.csv (the web page builds its numbers
   from the CSVs, so it is consistent by construction).
2. No overclaiming or outdated wording in the five versions: web page template, summary.md,
   slides, script, website (site/).
3. Every version still lists the four limitations.
Exit 1 with a list of problems if anything fails.  Usage:  python src/check_consistency.py
"""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TOTAL = "五大聯賽合計"
DOCS = {
    "網頁範本": ROOT / "src" / "page_template.html",
    "一頁摘要": ROOT / "outputs" / "summary.md",
    "簡報": ROOT / "slides" / "project" / "slides",
    "逐字稿": ROOT / "outputs" / "口頭報告逐字稿.md",
    "專題講稿": ROOT / "outputs" / "專題報告講稿.md",
    "網站": ROOT / "site",
    "情報報告": ROOT / "docs" / "05_情報報告.md",
    "報告簡報": ROOT / "slides" / "report" / "slides",
    "簡報講稿": ROOT / "outputs" / "情報報告簡報講稿.md",
}
# wording the project decided against (see PRD.md, section 8)
BANNED = ["很可能", "會讓裁判", "證明觀眾", "觀眾造成", "黃牌尚未", "黃牌還沒有", "黃牌、犯規沒有", "黃牌、犯規數字沒有"]
# each limitation needs at least one of these words in every version
LIMITS = {"相關不等於因果": ["因果"], "單一聯賽樣本小": ["樣本"], "空場定義": ["定義"], "查證範圍": ["查證", "抽查"]}


def read(p: Path) -> str:
    # site/doc-*.html render PRD.md, CLAUDE.md and SKILL.md, which quote the banned wording on purpose
    files = sorted(f for f in p.glob("*.html") if not f.name.startswith("doc-")) if p.is_dir() else [p]
    return "\n".join(f.read_text(encoding="utf-8") for f in files).replace("−", "-")


def signed(x):
    return f"{x:+.2f}"


def main():
    t = pd.read_csv(ROOT / "outputs" / "home_advantage_table.csv")
    r = pd.read_csv(ROOT / "outputs" / "regression.csv")
    tot = t[t.league == TOTAL].set_index("period")
    reg = r[r.league == TOTAL].set_index("outcome")
    # (slide file, label, value as shown)
    want = [
        ("drop", "進球差（疫情前）", signed(tot.loc["pre", "goal_diff"])),
        ("drop", "進球差（空場）", signed(tot.loc["empty", "goal_diff"])),
        ("drop", "進球差（回歸）", signed(tot.loc["return", "goal_diff"])),
        ("drop", "主場勝率（疫情前）", f"{tot.loc['pre', 'home_win'] * 100:.1f}%"),
        ("drop", "主場勝率（空場）", f"{tot.loc['empty', 'home_win'] * 100:.1f}%"),
        ("drop", "主場勝率（回歸）", f"{tot.loc['return', 'home_win'] * 100:.1f}%"),
        ("drop", "迴歸：空場進球差", signed(reg.loc["goal_diff", "empty_coef"])),
        ("cards", "黃牌差（疫情前）", signed(tot.loc["pre", "yellow_diff"])),
        ("cards", "黃牌差（空場）", signed(tot.loc["empty", "yellow_diff"])),
        ("cards", "黃牌差（回歸）", signed(tot.loc["return", "yellow_diff"])),
        ("cards", "迴歸：空場黃牌差", f"{reg.loc['yellow_diff', 'empty_coef']:.2f}"),
    ]
    text = {k: read(p) for k, p in DOCS.items()}
    problems = []
    for slide, name, val in want:
        s = read(DOCS["簡報"] / f"{slide}.html")
        if val not in s:
            problems.append(f"簡報 {slide}.html 找不到 {name} = {val}")
    want = {name: val for _, name, val in want}
    for name in ["進球差（疫情前）", "進球差（空場）", "主場勝率（空場）"]:
        v = want[name].lstrip("+")
        if v not in text["一頁摘要"]:
            problems.append(f"一頁摘要找不到 {name} = {want[name]}")
    talk = ["進球差（疫情前）", "進球差（空場）", "進球差（回歸）", "主場勝率（疫情前）", "主場勝率（空場）", "主場勝率（回歸）",
            "黃牌差（疫情前）", "黃牌差（空場）", "黃牌差（回歸）", "迴歸：空場黃牌差"]
    for name in talk:
        v = want[name].lstrip("+")
        if v not in text["專題講稿"]:
            problems.append(f"專題講稿找不到 {name} = {want[name]}")
    # research questions answered in the talk: differences vs pre with their 95% CIs (same method as the website)
    sys.path.insert(0, str(ROOT / "src"))
    from build_site import diff_ci
    for m, a, kind in [("home_win", "empty", "pct"), ("goal_diff", "empty", "num"), ("yellow_diff", "empty", "num"), ("foul_diff", "empty", "num")]:
        d, lo, hi = diff_ci(t, m, a)
        k = 100 if kind == "pct" else 1
        nums = [f"{abs(d * k):.{1 if kind == 'pct' else 2}f}"]
        if m in ("home_win", "goal_diff"):
            nums += [f"{lo * k:.{1 if kind == 'pct' else 2}f}", f"{hi * k:.{1 if kind == 'pct' else 2}f}"]
        for v in nums:
            if v not in text["專題講稿"]:
                problems.append(f"專題講稿的研究問題答案找不到 {m} 差 = {v}")
    # README "預期輸出的關鍵數字" must match the results files
    readme = (ROOT / "README.md").read_text(encoding="utf-8").replace("−", "-")
    nall = len(pd.read_csv(ROOT / "data" / "matches.csv", usecols=["HomeTeam"])) if (ROOT / "data" / "matches.csv").exists() else None
    exp = [f"{int(tot.n.sum()):,}"] + [f"{int(tot.n[p]):,}" for p in ["pre", "empty", "return"]]
    exp += [f"{tot.home_win[p]:.3f}" for p in ["pre", "empty", "return"]] + [signed(tot.goal_diff[p]) for p in ["pre", "empty", "return"]]
    exp += [signed(tot.yellow_diff[p]) for p in ["pre", "empty", "return"]]
    exp += [signed(reg.loc["goal_diff", "empty_coef"]), signed(reg.loc["yellow_diff", "empty_coef"])]
    if nall:
        exp.append(f"{nall:,}")
    for v in exp:
        if f"**{v}**" not in readme:
            problems.append(f"README 預期輸出找不到 {v}")
    for doc, s in text.items():
        for w in BANNED:
            if w in s:
                problems.append(f"{doc} 出現不該用的說法：「{w}」")
        for lim, words in LIMITS.items():
            if not any(w in s for w in words):
                problems.append(f"{doc} 缺少限制：{lim}")
    if problems:
        print("一致性檢查不通過：")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print(f"一致性檢查通過：{len(want)} 個關鍵數字、{len(BANNED)} 個禁用說法、{len(LIMITS)} 項限制，{len(DOCS)} 個版本都一致。")


if __name__ == "__main__":
    main()
