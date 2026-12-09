"""A small Markdown-to-HTML converter for the project documents (no third-party packages).

Covers what PRD.md, CLAUDE.md and SKILL.md use: YAML front matter, headings, paragraphs,
bold, inline code, links, fenced code, tables, ordered/unordered lists (one level of nesting),
block quotes and horizontal rules.
"""
import re
from html import escape


def front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def slug(s, used):
    base = re.sub(r"[^\w一-鿿-]+", "-", s).strip("-").lower() or "s"
    k, i = base, 2
    while k in used:
        k, i = f"{base}-{i}", i + 1
    used.add(k)
    return k


def inline(s, link):
    parts = re.split(r"(`[^`]+`)", s)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f"<code>{escape(p[1:-1])}</code>")
            continue
        p = escape(p, quote=False)
        p = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{escape(link(m.group(2)))}">{m.group(1)}</a>', p)
        p = re.sub(r"(?<![\"=>])(https?://[^\s<）)]+)", r'<a href="\1">\1</a>', p)
        p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
        out.append(p)
    return "".join(out)


def convert(text, link=lambda u: u):
    """Return (html, toc) where toc is a list of (level, id, title)."""
    lines = text.replace("\r\n", "\n").split("\n")
    html, toc, used, i = [], [], set(), 0
    para = []

    def flush():
        if para:
            html.append(f"<p>{inline(' '.join(para), link)}</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            flush()
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            html.append(f"<pre><code>{escape(chr(10).join(lines[i + 1:j]))}</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            flush()
            lv, title = len(m.group(1)), m.group(2).strip()
            sid = slug(re.sub(r"<[^>]+>|`", "", title), used)
            if lv in (2, 3):
                toc.append((lv, sid, re.sub(r"\*\*|`", "", title)))
            html.append(f'<h{lv} id="{sid}">{inline(title, link)}</h{lv}>')
            i += 1
            continue
        if re.match(r"^\s*---+\s*$", ln):
            flush()
            html.append("<hr>")
            i += 1
            continue
        if ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.match(r"^:?-+:?$", c) for c in r)]
            t = "<tr>" + "".join(f"<th>{inline(c, link)}</th>" for c in head) + "</tr>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c, link)}</td>" for c in r) + "</tr>" for r in body)
            html.append(f'<div class="tw"><table>{t}</table></div>')
            continue
        if ln.startswith(">"):
            flush()
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i].lstrip(">").strip())
                i += 1
            html.append(f"<blockquote>{''.join(f'<p>{inline(x, link)}</p>' for x in q if x)}</blockquote>")
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", ln)
        if m:
            flush()
            items, j = [], i
            ordered = m.group(2)[0].isdigit()
            while j < len(lines):
                mm = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", lines[j])
                if mm:
                    items.append((len(mm.group(1)), mm.group(3)))
                elif lines[j].startswith("   ") and lines[j].strip() and items:
                    items[-1] = (items[-1][0], items[-1][1] + " " + lines[j].strip())
                else:
                    break
                j += 1
            tag = "ol" if ordered else "ul"
            out, open_sub = [f"<{tag}>"], False
            for ind, txt in items:
                if ind >= 2 and not open_sub:
                    out[-1] = out[-1][:-5] if out[-1].endswith("</li>") else out[-1]
                    out.append("<ul>")
                    open_sub = True
                elif ind < 2 and open_sub:
                    out.append("</ul></li>")
                    open_sub = False
                out.append(f"<li>{inline(txt, link)}</li>")
            if open_sub:
                out.append("</ul></li>")
            out.append(f"</{tag}>")
            html.append("".join(out))
            i = j
            continue
        if not ln.strip():
            flush()
        else:
            para.append(ln.strip())
        i += 1
    flush()
    return "\n".join(html), toc
