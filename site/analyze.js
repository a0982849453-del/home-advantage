// Interactive home-advantage analysis, runs entirely in the browser.
// Built-in data: site/data/matches.json (written by scripts/build_site.py).
// Same methods as scripts/analyze.py: Wilson 95% CI for the home-win rate,
// normal-approximation 95% CI (sd with ddof=1) for mean differences.
"use strict";
const PZH = { pre: "疫情前", empty: "空場期", return: "觀眾回歸" };
const LZH = { "Premier League": "英超", "La Liga": "西甲", "Bundesliga": "德甲", "Serie A": "義甲", "Ligue 1": "法甲" };
const DIV = { E0: "Premier League", D1: "Bundesliga", I1: "Serie A", SP1: "La Liga", F1: "Ligue 1" };
const MET = {
  home_win: { name: "主場勝率", kind: "pct", f: r => (r.hg > r.ag ? 1 : 0) },
  goal_diff: { name: "主客進球差", kind: "num", unit: "球", f: r => r.hg - r.ag },
  yellow_diff: { name: "黃牌主客差", kind: "num", unit: "張", f: r => r.hy - r.ay },
  foul_diff: { name: "犯規主客差", kind: "num", unit: "次", f: r => r.hf - r.af },
  shot_diff: { name: "射門主客差", kind: "num", unit: "次", f: r => r.hs - r.as },
};
const Z = 1.96;
let BUILT = [], UP = [], PERIODS = [];
const $ = id => document.getElementById(id);
const lname = l => LZH[l] || l;
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// ---------- data ----------
async function loadBuilt() {
  const j = await (await fetch("data/matches.json")).json();
  PERIODS = j.periods;
  BUILT = j.rows.map(r => ({
    league: j.leagues[r[0]], date: String(r[1]).replace(/(\d{4})(\d{2})(\d{2})/, "$1-$2-$3"),
    home: j.teams[r[2]], away: j.teams[r[3]], hg: r[4], ag: r[5], hs: r[6], as: r[7], hf: r[8], af: r[9],
    hy: r[10], ay: r[11], season: j.seasons[r[12]], period: j.pcodes[r[13]], src: "內建",
  }));
}

function periodOf(league, date) {
  let p = DIV_LEAGUES.has(league) ? "excluded" : null;
  for (const x of PERIODS) if (x.league === league && date >= x.start && date <= x.end) p = x.period;
  return p;
}
const DIV_LEAGUES = new Set(Object.values(DIV));

function parseCSV(text) {
  const rows = []; let row = [], cur = "", q = false;
  text = text.replace(/^﻿/, "");
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { cur += '"'; i++; } else q = false; } else cur += c; }
    else if (c === '"') q = true;
    else if (c === ",") { row.push(cur); cur = ""; }
    else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; row.push(cur); rows.push(row); row = []; cur = ""; }
    else cur += c;
  }
  if (cur || row.length) { row.push(cur); rows.push(row); }
  return rows.filter(r => r.some(v => v.trim() !== ""));
}

function toISO(d) {
  let m = d.trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{2}|\d{4})$/);
  if (m) { let y = +m[3]; if (y < 100) y += 2000; return `${y}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`; }
  m = d.trim().match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[1]}-${m[2]}-${m[3]}` : null;
}

function seasonOf(iso) { // season of the file = season of its earliest match
  const y = +iso.slice(0, 4), m = +iso.slice(5, 7);
  const a = m >= 6 ? y : y - 1;
  return `${a}/${String(a + 1).slice(2)}`;
}

function readUpload(name, text) {
  const t = parseCSV(text);
  if (t.length < 2) throw new Error(`${name}：檔案是空的`);
  const h = t[0].map(s => s.trim());
  const need = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"];
  const miss = need.filter(c => !h.includes(c));
  if (miss.length) throw new Error(`${name}：缺少欄位 ${miss.join("、")}（需要 football-data.co.uk 格式的 CSV）`);
  const ix = c => h.indexOf(c);
  const num = (r, c) => (ix(c) < 0 || r[ix(c)] === undefined || r[ix(c)].trim() === "" ? NaN : +r[ix(c)]);
  const out = []; let skip = 0;
  for (const r of t.slice(1)) {
    const date = toISO(r[ix("Date")] || ""), hg = num(r, "FTHG"), ag = num(r, "FTAG");
    if (!date || isNaN(hg) || isNaN(ag)) { skip++; continue; }
    const div = ix("Div") >= 0 ? (r[ix("Div")] || "").trim() : "";
    const league = DIV[div] || div || name.replace(/\.csv$/i, "");
    out.push({ league, date, home: r[ix("HomeTeam")].trim(), away: r[ix("AwayTeam")].trim(), hg, ag,
      hs: num(r, "HS"), as: num(r, "AS"), hf: num(r, "HF"), af: num(r, "AF"), hy: num(r, "HY"), ay: num(r, "AY"), src: name });
  }
  if (!out.length) throw new Error(`${name}：沒有可用的比賽列`);
  const season = seasonOf(out.map(r => r.date).sort()[0]);
  for (const r of out) { r.season = season; r.period = periodOf(r.league, r.date); }
  return { rows: out, skip };
}

// ---------- statistics ----------
function stat(rows, metric) {
  const m = MET[metric];
  const x = rows.map(m.f).filter(v => !isNaN(v));
  const n = x.length;
  if (!n) return { n: 0 };
  const mean = x.reduce((a, b) => a + b, 0) / n;
  if (m.kind === "pct") {
    const p = mean, d = 1 + Z * Z / n, c = (p + Z * Z / (2 * n)) / d;
    const hw = Z * Math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d;
    return { n, v: p, lo: c - hw, hi: c + hw, se: Math.sqrt(p * (1 - p) / n) };
  }
  const sd = n > 1 ? Math.sqrt(x.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1)) : NaN;
  const se = sd / Math.sqrt(n);
  return { n, v: mean, lo: mean - Z * se, hi: mean + Z * se, se };
}

function pool(src) {
  return src === "built" ? BUILT : src === "upload" ? UP : BUILT.concat(UP);
}

function groupsOf(opt) {
  if (opt.mode === "period") return ["pre", "empty", "return"].map(p => ({ name: PZH[p], test: r => r.period === p }));
  return opt.ranges.map(g => ({ name: g.name, test: r => r.date >= g.start && r.date <= g.end }));
}

function analyze(opt) {
  const rows = pool(opt.source).filter(r => opt.leagues.includes(r.league) && r.season >= opt.s0 && r.season <= opt.s1 &&
    (!opt.team || r.home === opt.team));
  const gs = groupsOf(opt);
  const run = (rs, league) => {
    const res = gs.map(g => ({ league, group: g.name, ...stat(rs.filter(g.test), opt.metric) }));
    const b = res[0];
    for (const r of res.slice(1)) {
      if (!r.n || !b.n) continue;
      r.d = r.v - b.v; const se = Math.sqrt(r.se ** 2 + b.se ** 2);
      r.dlo = r.d - Z * se; r.dhi = r.d + Z * se;
    }
    return res;
  };
  const all = run(rows, "全部所選");
  const by = opt.byLeague ? opt.leagues.flatMap(l => run(rows.filter(r => r.league === l), l)) : [];
  return { all, by, total: rows.length };
}

// ---------- formatting ----------
const sgn = (x, d = 2) => (x >= 0 ? "+" : "−") + Math.abs(x).toFixed(d);
function fv(kind, x) { return kind === "pct" ? (x * 100).toFixed(1) + "%" : sgn(x); }
function fd(kind, x) { return kind === "pct" ? sgn(x * 100, 1) + " 個百分點" : sgn(x); }
function fci(kind, lo, hi, diff) {
  if (kind === "pct" && !diff) return `${(lo * 100).toFixed(1)}%–${(hi * 100).toFixed(1)}%`;
  if (kind === "pct") return `${sgn(lo * 100, 1)} 至 ${sgn(hi * 100, 1)}`;
  return `${sgn(lo)} 至 ${sgn(hi)}`;
}
const verdict = r => (r.dlo > 0 || r.dhi < 0) ? '<span class="ok">差異明顯</span>' : '<span class="no">不能確定有差別</span>';

// ---------- UI ----------
function readForm() {
  const ranges = [...document.querySelectorAll(".rg")].map(el => ({
    name: el.querySelector(".rn").value.trim() || "未命名", start: el.querySelector(".rs").value, end: el.querySelector(".re").value,
  })).filter(g => g.start && g.end);
  return {
    source: document.querySelector("input[name=src]:checked").value,
    leagues: [...document.querySelectorAll("#leagues input:checked")].map(i => i.value),
    s0: $("s0").value, s1: $("s1").value, team: $("team").value.trim(),
    mode: document.querySelector("input[name=mode]:checked").value, ranges,
    metric: $("metric").value, byLeague: $("bylg").checked,
  };
}

function refreshChoices() {
  const p = pool(document.querySelector("input[name=src]:checked").value);
  const keep = new Set([...document.querySelectorAll("#leagues input")].filter(i => i.checked).map(i => i.value));
  const first = !document.querySelector("#leagues input");
  const ORD = Object.keys(LZH), rank = l => (ORD.includes(l) ? ORD.indexOf(l) : 99);
  const ls = [...new Set(p.map(r => r.league))].sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
  $("leagues").innerHTML = ls.map(l => `<label><input type="checkbox" value="${esc(l)}" ${first || keep.has(l) ? "checked" : ""}> ${esc(lname(l))}</label>`).join("");
  const ss = [...new Set(p.map(r => r.season))].sort();
  const keepS0 = $("s0").value, keepS1 = $("s1").value;
  $("s0").innerHTML = $("s1").innerHTML = ss.map(s => `<option>${s}</option>`).join("");
  $("s0").value = ss.includes(keepS0) ? keepS0 : ss[0]; $("s1").value = ss.includes(keepS1) ? keepS1 : ss[ss.length - 1];
  $("teams").innerHTML = [...new Set(p.map(r => r.home))].sort().map(t => `<option value="${esc(t)}">`).join("");
  $("nmatch").textContent = p.length.toLocaleString();
}

function chart(res, kind) {
  const ok = res.filter(r => r.n);
  if (!ok.length) return "";
  const W = Math.max(320, Math.min(760, $("out").clientWidth || 720)), L = W < 500 ? 96 : 130, R = W < 500 ? 58 : 70, row = 46, H = ok.length * row + 34;
  let lo = Math.min(...ok.map(r => r.lo)), hi = Math.max(...ok.map(r => r.hi));
  if (kind !== "pct") { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
  const pad = (hi - lo) * 0.08 || 0.1; lo -= pad; hi += pad;
  const x = v => L + (v - lo) / (hi - lo) * (W - L - R);
  const ref = kind === "pct" ? ok[0].v : 0;
  const col = ["var(--pre)", "var(--emp)", "var(--ret)", "var(--link)"];
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="分析結果圖"><line x1="${x(ref)}" x2="${x(ref)}" y1="0" y2="${H - 24}" stroke="var(--mute)" stroke-dasharray="4 3"/>`;
  s += `<text class="ax" x="${x(ref)}" y="${H - 6}" text-anchor="middle">${kind === "pct" ? "基準：" + esc(ok[0].group) + " " + fv(kind, ref) : "0（沒有主場優勢）"}</text>`;
  ok.forEach((r, i) => {
    const y = 20 + i * row, c = col[i % col.length];
    s += `<text x="0" y="${y + 5}">${esc(r.group)}</text>`;
    s += `<line x1="${x(r.lo)}" x2="${x(r.hi)}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="5" stroke-linecap="round" opacity=".5"/>`;
    s += `<circle cx="${x(r.v)}" cy="${y}" r="7" fill="${c}"/>`;
    s += `<text x="${x(r.v)}" y="${y - 12}" text-anchor="middle" style="fill:${c}">${fv(kind, r.v)}</text>`;
    s += `<text class="ax" x="${W}" y="${y + 5}" text-anchor="end">n = ${r.n.toLocaleString()}</text>`;
  });
  return s + "</svg>";
}

function table(res, kind, withLeague) {
  const head = `<tr>${withLeague ? "<th>聯賽</th>" : ""}<th>組別</th><th class="r">場數 n</th><th class="r">數值</th><th class="r">95% 信賴區間</th><th class="r">和第一組的差</th><th class="r">差的 95% 信賴區間</th><th>判讀</th></tr>`;
  const body = res.map(r => `<tr>${withLeague ? `<td>${esc(lname(r.league))}</td>` : ""}<td>${esc(r.group)}</td><td class="r num">${r.n.toLocaleString()}</td>` +
    (r.n ? `<td class="r num">${fv(kind, r.v)}</td><td class="r">${fci(kind, r.lo, r.hi)}</td>` : `<td class="r">—</td><td class="r">沒有比賽</td>`) +
    (r.d !== undefined ? `<td class="r num">${fd(kind, r.d)}</td><td class="r">${fci(kind, r.dlo, r.dhi, true)}</td><td>${verdict(r)}</td>` : `<td class="r">${r === res.find(q => q.league === r.league) ? "（基準）" : "—"}</td><td></td><td></td>`) +
    "</tr>").join("");
  return `<div class="tw"><table>${head}${body}</table></div>`;
}

function sentence(res, opt) {
  const m = MET[opt.metric], b = res[0];
  if (!b.n) return `<p>第一組「${esc(b.group)}」沒有比賽，請調整條件。</p>`;
  const parts = [`<b>${esc(b.group)}</b>的${m.name}是 <b class="num">${fv(m.kind, b.v)}</b>（${b.n.toLocaleString()} 場）。`];
  for (const r of res.slice(1)) {
    if (!r.n) { parts.push(`「${esc(r.group)}」沒有符合條件的比賽。`); continue; }
    const sig = r.dlo > 0 || r.dhi < 0;
    parts.push(`<b>${esc(r.group)}</b>是 <b class="num">${fv(m.kind, r.v)}</b>（${r.n.toLocaleString()} 場），差 ${fd(m.kind, r.d)}，` +
      (sig ? "差的信賴區間不含 0，<b>差異明顯</b>。" : "差的信賴區間含 0，<b>不能確定有差別</b>。"));
  }
  const warn = [];
  if (res.some(r => r.n && r.n < 100)) warn.push("有組別少於 100 場，信賴區間很寬，結論請保守。");
  if (opt.team) warn.push(`只計算「${esc(opt.team)}」當主隊的比賽。`);
  warn.push("這是描述差異，不代表因果：同時期可能還有其他改變（例如換人規則、賽程、VAR）。");
  return `<p>${parts.join("")}</p><p class="sub" style="margin:8px 0 0">${warn.join(" ")}</p>`;
}

let LAST = null;
function run() {
  const opt = readForm(), out = $("out");
  if (!opt.leagues.length) { out.innerHTML = '<p class="no">請至少選一個聯賽。</p>'; return; }
  if (opt.s0 > opt.s1) { out.innerHTML = '<p class="no">起始球季晚於結束球季，請調整。</p>'; return; }
  if (opt.mode === "custom" && opt.ranges.length < 2) { out.innerHTML = '<p class="no">自訂比較至少要填兩個完整的日期區間。</p>'; return; }
  if (opt.mode === "period" && !pool(opt.source).some(r => r.period)) { out.innerHTML = '<p class="no">這份資料沒有疫情時期資訊（只有五大聯賽有），請改用「自訂日期區間」。</p>'; return; }
  const res = analyze(opt), kind = MET[opt.metric].kind;
  LAST = { opt, res };
  out.innerHTML = `<h2>${MET[opt.metric].name}：${esc(opt.leagues.map(lname).join("、"))}，${opt.s0}–${opt.s1}</h2>` +
    sentence(res.all, opt) + `<figure class="pan all" style="margin-top:18px">${chart(res.all, kind)}</figure>` +
    table(res.all, kind, false) + (res.by.length ? `<h3 style="margin-top:28px">各聯賽分開看</h3>${table(res.by, kind, true)}` : "") +
    `<p style="margin-top:16px"><button type="button" id="dl">下載結果 CSV</button></p>`;
  $("dl").onclick = download;
}

function download() {
  const { opt, res } = LAST, k = MET[opt.metric].kind;
  const rows = [["metric", "league", "group", "n", "value", "ci_lo", "ci_hi", "diff_vs_first", "diff_lo", "diff_hi"]];
  for (const r of res.all.concat(res.by)) rows.push([opt.metric, r.league, r.group, r.n, r.v, r.lo, r.hi, r.d ?? "", r.dlo ?? "", r.dhi ?? ""]);
  const csv = "﻿" + rows.map(r => r.map(v => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.download = `home_advantage_${opt.metric}.csv`; a.click();
}

function setRanges(list) {
  $("ranges").innerHTML = list.map(g => `<div class="rg"><input class="rn" value="${esc(g[0])}" aria-label="組名">` +
    `<input class="rs" type="date" value="${g[1]}" aria-label="開始日"><span>至</span><input class="re" type="date" value="${g[2]}" aria-label="結束日"></div>`).join("");
}

const EXAMPLES = {
  ex1: { metric: "goal_diff", mode: "period", leagues: "all" },
  ex2: { metric: "yellow_diff", mode: "period", leagues: ["Premier League"], bylg: false },
  ex3: { metric: "home_win", mode: "custom", leagues: "all", ranges: [["2019/20 停賽前", "2019-08-01", "2020-03-08"], ["2020 復賽後", "2020-05-16", "2020-08-31"]] },
  ex4: { metric: "goal_diff", mode: "period", leagues: "all", bylg: true },
};
function example(k) {
  const e = EXAMPLES[k];
  document.querySelector("input[name=src][value=built]").checked = true; refreshChoices();
  $("metric").value = e.metric; document.querySelector(`input[name=mode][value=${e.mode}]`).checked = true;
  document.querySelectorAll("#leagues input").forEach(i => { i.checked = e.leagues === "all" || e.leagues.includes(i.value); });
  if (e.ranges) setRanges(e.ranges.concat([["", "", ""]]));
  $("bylg").checked = !!e.bylg; $("team").value = "";
  const ss = [...$("s0").options].map(o => o.value); $("s0").value = ss[0]; $("s1").value = ss[ss.length - 1];
  toggleMode(); run();
}
function toggleMode() { $("custom").hidden = document.querySelector("input[name=mode]:checked").value !== "custom"; }

async function main() {
  try { await loadBuilt(); } catch (e) { $("out").innerHTML = '<p class="no">內建資料載入失敗，請重新整理頁面。</p>'; return; }
  setRanges([["疫情前", "2017-08-01", "2020-03-08"], ["空場期", "2020-05-16", "2021-05-23"], ["", "", ""]]);
  refreshChoices();
  document.querySelectorAll("input[name=src]").forEach(i => i.addEventListener("change", () => { refreshChoices(); run(); }));
  document.querySelectorAll("input[name=mode]").forEach(i => i.addEventListener("change", () => { toggleMode(); run(); }));
  $("form").addEventListener("submit", e => { e.preventDefault(); run(); });
  $("form").addEventListener("change", e => { if (e.target.name !== "src" && e.target.name !== "mode" && e.target.id !== "file") run(); });
  document.querySelectorAll("[data-ex]").forEach(b => b.addEventListener("click", () => example(b.dataset.ex)));
  $("file").addEventListener("change", async e => {
    const msg = []; let added = 0;
    for (const f of e.target.files) {
      try { const { rows, skip } = readUpload(f.name, await f.text()); UP = UP.concat(rows); added += rows.length;
        msg.push(`${esc(f.name)}：${rows.length} 場（${esc(lname(rows[0].league))} ${rows[0].season}）${skip ? `，略過 ${skip} 列缺比分` : ""}`); }
      catch (err) { msg.push(`<span class="no">${esc(err.message)}</span>`); }
    }
    $("upmsg").innerHTML = msg.join("<br>") + (added ? `<br>已上傳合計 ${UP.length.toLocaleString()} 場。資料只在你的瀏覽器裡處理，不會傳到任何伺服器。` : "");
    if (added) { document.querySelector("input[name=src][value=" + (UP.length ? "upload" : "built") + "]").checked = true; refreshChoices(); run(); }
    e.target.value = "";
  });
  $("clearup").addEventListener("click", () => { UP = []; $("upmsg").textContent = "已清除上傳的資料。"; document.querySelector("input[name=src][value=built]").checked = true; refreshChoices(); run(); });
  toggleMode(); run();
}
window.HA = { analyze, stat, get BUILT() { return BUILT; } };
main();
