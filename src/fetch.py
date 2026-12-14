"""Polite downloading used by download.py and verify_sample.py.

The four things every fetch does (course rule 4.5):
  1. Cache    - a file already on disk is never downloaded again (delete it to refresh).
  2. Throttle - at least DELAY seconds between two network requests.
  3. Retry    - up to RETRIES attempts with growing waits on network errors, 429 and 5xx.
  4. Log      - every request (or cache hit) is appended to data/fetch_log.csv with time, URL,
                HTTP status, size and SHA-256.
"""
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import time

import requests

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "data" / "fetch_log.csv"
USER_AGENT = "home-advantage-course-project/1.0 (non-commercial student research; not an AI training crawler)"
DELAY = 2.0
RETRIES = 3
_last = 0.0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _log(url, result, status, path):
    new = not LOG.exists()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time_utc", "url", "result", "http_status", "bytes", "sha256", "file"])
        size = path.stat().st_size if path.exists() else 0
        w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), url, result, status, size,
                    sha256(path) if path.exists() else "", path.relative_to(ROOT).as_posix()])


def get(url: str, path: Path, text: bool = False) -> str:
    """Download url to path unless it is cached. Returns 'cached' or 'downloaded'."""
    global _last
    if path.exists():
        _log(url, "cached", "", path)
        return "cached"
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, RETRIES + 1):
        wait = DELAY - (time.monotonic() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
        try:
            r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                raise requests.HTTPError(f"HTTP {r.status_code}", response=r)
            r.raise_for_status()
        except requests.RequestException as e:
            status = getattr(getattr(e, "response", None), "status_code", "") or type(e).__name__
            _log(url, f"failed (attempt {attempt})", status, path)
            if attempt == RETRIES:
                raise
            time.sleep(DELAY * 2 ** attempt)
            continue
        if text:
            path.write_text(r.text, encoding="utf-8")
        else:
            path.write_bytes(r.content)
        _log(url, "downloaded", r.status_code, path)
        return "downloaded"
