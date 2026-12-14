"""Export Claude Code conversation transcripts (.jsonl) to readable Markdown for docs/ai_logs/.

Keeps the user's messages, Claude's replies and a one-line note for every tool call (tool name and
a short excerpt of its input). Tool results are left out (they are long and repeat file contents).
Masks e-mail addresses, API-key-like strings and local user paths before writing.

Usage:  python src/export_ai_logs.py <transcript.jsonl> [more.jsonl ...]
Transcripts live in %USERPROFILE%/.claude/projects/<project>/ . Not part of run_all.py.
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "ai_logs"
MASKS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[已遮蔽：電子郵件]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b"), "[已遮蔽：金鑰]"),
    (re.compile(r"(?i)(password|passwd|token|api[_-]?key)\s*[:=]\s*\S+"), r"\1=[已遮蔽]"),
    (re.compile(r"(?i)C:[\\/]+Users[\\/]+[^\\/\s]+"), r"C:\\Users\\[使用者]"),
]


def mask(s: str) -> str:
    for rx, rep in MASKS:
        s = rx.sub(rep, s)
    return s


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")


def export(path: Path):
    lines, first, model = [], None, set()
    for raw in path.open(encoding="utf-8"):
        try:
            d = json.loads(raw)
        except json.JSONDecodeError:
            continue
        ts = d.get("timestamp", "")[:16].replace("T", " ")
        msg = d.get("message") or {}
        if d.get("type") == "user" and not d.get("isMeta"):
            c = msg.get("content")
            if isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
                continue
            t = text_of(c).strip()
            if not t or t.startswith(("<system-reminder>", "<command-", "<local-command")):
                continue
            first = first or ts
            lines.append(f"\n### 使用者（{ts} UTC）\n\n{t}\n")
        elif d.get("type") == "assistant":
            model.add(msg.get("model", ""))
            for x in msg.get("content", []):
                if x.get("type") == "text" and x["text"].strip():
                    lines.append(f"\n**Claude（{ts} UTC）：**\n\n{x['text'].strip()}\n")
                elif x.get("type") == "tool_use":
                    inp = x.get("input", {})
                    hint = inp.get("description") or inp.get("command") or inp.get("file_path") or inp.get("url") or ""
                    lines.append(f"- 〔工具〕`{x.get('name')}`：{str(hint).replace(chr(10), ' ')[:160]}")
    model.discard("")
    day = (first or "unknown")[:10]
    out = OUT / f"{day}_{path.stem[:8]}.md"
    head = (f"# Claude Code 對話匯出：{day}\n\n- 工具：Claude Code（桌面版）\n- 模型：{', '.join(sorted(model)) or '未記錄'}\n"
            f"- 原始紀錄檔：`{path.name}`\n- 已遮蔽：電子郵件、類似金鑰的字串、本機使用者路徑。工具執行結果未收錄。\n")
    OUT.mkdir(parents=True, exist_ok=True)
    out.write_text(mask(head + "\n".join(lines)), encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    for a in sys.argv[1:]:
        export(Path(a))
