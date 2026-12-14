"""Run the whole pipeline from scratch with one command:  python src/run_all.py

Steps run in order and the run stops at the first failure. Downloads are cached (src/fetch.py),
so a second run is fast. The only randomness is the spot-check sample, fixed by random_state=2026
in src/verify_sample.py. PDF steps need Microsoft Edge (Windows); skip them with --no-pdf.
"""
from pathlib import Path
import os
import subprocess
import sys
import time

SRC = Path(__file__).resolve().parent
STEPS = [
    ("download.py", "下載資料（快取、節流、重試、紀錄）並核對雜湊值"),
    ("analyze.py", "分期、計算三個時期的指標與 95% 信賴區間、畫圖"),
    ("verify_sample.py", "每聯賽抽 10 場與維基百科比對比分"),
    ("data_checks.py", "四步查證：數量、抽樣、極端值、缺漏 → docs/04_查證紀錄.md"),
    ("regression.py", "控制球隊強弱的迴歸"),
    ("build_report.py", "情報報告 docs/05_情報報告.md"),
    ("build_report_slides.py", "情報報告簡報與講稿"),
    ("build_page.py", "一頁摘要網頁"),
    ("make_pdf.py", "一頁摘要 PDF"),
    ("make_slides_pdf.py", "研究結果簡報 PDF（6 頁）"),
    ("make_slides_pdf.py report", "情報報告簡報 PDF（12 頁）"),
    ("build_site.py", "專題網站 site/"),
    ("make_handin.py", "交作業用的 PDF"),
    ("check_consistency.py", "各版本數字與用字一致性檢查"),
    ("check_counts.py", "筆數檢查"),
]
PDF = {"make_pdf.py", "make_slides_pdf.py", "make_slides_pdf.py report", "make_handin.py"}


def main():
    no_pdf = "--no-pdf" in sys.argv
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    t0 = time.time()
    for i, (script, what) in enumerate(STEPS, 1):
        if no_pdf and script in PDF:
            print(f"[{i}/{len(STEPS)}] 略過 {script}（--no-pdf）")
            continue
        print(f"\n[{i}/{len(STEPS)}] {script}：{what}", flush=True)
        name, *args = script.split()
        r = subprocess.run([sys.executable, str(SRC / name), *args], env=env)
        if r.returncode != 0:
            sys.exit(f"\n停止：{script} 失敗（exit {r.returncode}）。修好後再執行一次 python src/run_all.py")
    print(f"\n全部完成，用時 {time.time() - t0:.0f} 秒。關鍵數字見 README.md 的「預期輸出」。")


if __name__ == "__main__":
    main()
