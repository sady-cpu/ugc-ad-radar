"""Render the ranked ads into one self-contained HTML dashboard (edit the look here)."""
from __future__ import annotations

import json
from pathlib import Path

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>__TITLE__</title>
<style>
:root{--bg:#0f1115;--panel:#171a21;--line:#262a33;--text:#e8eaed;--muted:#9aa0a6;--accent:#7c9cff;--up:#3ecf8e;--down:#ff6b6b;--new:#ffb547}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif;background:var(--bg);color:var(--text)}
header{padding:28px 32px 8px;display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px}
h1{margin:0;font-size:22px;font-weight:650;letter-spacing:-.01em}.sub{color:var(--muted);font-size:13px;margin-top:4px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;padding:16px 32px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.kpi b{display:block;font-size:24px;font-weight:650;font-variant-numeric:tabular-nums}.kpi span{color:var(--muted);font-size:12px}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:8px 32px 16px;position:sticky;top:0;background:var(--bg);z-index:5;border-bottom:1px solid var(--line)}
.chip{border:1px solid var(--line);background:var(--panel);color:var(--text);border-radius:999px;padding:6px 12px;cursor:pointer;font:inherit;font-size:13px}
.chip.on{background:var(--accent);border-color:var(--accent);color:#0b0d12;font-weight:600}
select,input{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:6px 10px;font:inherit;font-size:13px}
input{min-width:200px}.sp{flex:1}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px;padding:20px 32px 48px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.media{position:relative;aspect-ratio:9/16;max-height:420px;background:#000;cursor:pointer}
.media img,.media video{width:100%;height:100%;object-fit:cover;display:block}
.media .ph{display:flex;align-items:center;justify-content:center;height:100%;color:var(--muted);font-size:12px}
.play{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;pointer-events:none}
.play i{width:52px;height:52px;border-radius:50%;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center}
.play i:after{content:"";border-left:16px solid #fff;border-top:10px solid transparent;border-bottom:10px solid transparent;margin-left:4px}
.rank{position:absolute;top:10px;left:10px;background:rgba(0,0,0,.72);border-radius:8px;padding:4px 9px;font-weight:700;font-size:15px}
.delta{position:absolute;top:10px;right:10px;border-radius:8px;padding:3px 8px;font-size:12px;font-weight:700;background:rgba(0,0,0,.72)}
.up{color:var(--up)}.down{color:var(--down)}.nw{color:var(--new)}
.body{padding:12px 14px 14px;display:flex;flex-direction:column;gap:8px;flex:1}
.top{display:flex;justify-content:space-between;gap:8px;align-items:baseline}
.comp{font-weight:650}.page{color:var(--muted);font-size:12px}
.score{font-variant-numeric:tabular-nums;font-weight:700;font-size:18px}
.meter{height:5px;border-radius:3px;background:var(--line);overflow:hidden}.meter>div{height:100%;background:var(--accent)}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;text-align:center}
.stats div{background:var(--bg);border-radius:8px;padding:6px 2px}.stats b{display:block;font-variant-numeric:tabular-nums}.stats span{font-size:11px;color:var(--muted)}
.tag{display:inline-block;font-size:11px;padding:2px 8px;border-radius:999px;background:#232838;color:#b9c5ff}
.hook{font-size:13px}.hook em{color:var(--muted);font-style:normal}
.copy{color:var(--muted);font-size:12.5px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.foot a{white-space:nowrap}.foot{gap:8px;display:flex;justify-content:space-between;align-items:center;margin-top:auto;font-size:12px;color:var(--muted)}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.empty{padding:60px 32px;text-align:center;color:var(--muted)}
details{padding:0 32px 32px;color:var(--muted);font-size:12.5px}summary{cursor:pointer}
</style></head><body>
<header><div><h1>__TITLE__</h1><div class="sub" id="sub"></div></div></header>
<section class="kpis" id="kpis"></section>
<div class="bar" id="bar"></div>
<main class="grid" id="grid"></main>
<details><summary>How the score works</summary>
<p>Meta doesn't publish spend or impressions for commercial ads, so performance is inferred from what advertisers do with winners.
Each signal is a 0–1 percentile among today's UGC video ads, weighted: <span id="w"></span>.
<b>Impressions</b> = position in Meta's "sort by total impressions" list for that competitor ·
<b>Longevity</b> = days the ad has been running · <b>Variants</b> = how many ads reuse this creative ·
<b>Placements</b> = number of Meta surfaces it runs on. UGC detection: __METHOD__.</p></details>
<script>
const D = __DATA__;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let comp = "All", sort = "rank", q = "", onlyNew = false;
document.getElementById("sub").textContent = `Updated ${D.run_date} · ${D.source} · ${D.ads.length} ranked UGC video ads`;
document.getElementById("w").textContent = Object.entries(D.weights).map(([k,v])=>`${k} ${Math.round(v*100)}%`).join(", ");
const comps = ["All", ...new Set(D.ads.map(a => a.competitor))];
function kpis(){
  const n = D.ads.filter(a => a.is_new).length;
  const byC = comps.slice(1).map(c => [c, D.ads.filter(a => a.competitor===c).length]).sort((a,b)=>b[1]-a[1]);
  const longest = Math.max(0, ...D.ads.map(a => a.days_running||0));
  document.getElementById("kpis").innerHTML =
    `<div class="kpi"><b>${D.ads.length}</b><span>UGC ads ranked</span></div>`+
    `<div class="kpi"><b>${D.scanned}</b><span>video ads scanned</span></div>`+
    `<div class="kpi"><b class="nw">${n}</b><span>new in ranking today</span></div>`+
    `<div class="kpi"><b>${longest}d</b><span>longest-running UGC ad</span></div>`+
    byC.map(([c,k])=>`<div class="kpi"><b>${k}</b><span>${esc(c)}</span></div>`).join("");
}
function bar(){
  document.getElementById("bar").innerHTML =
    comps.map(c=>`<button class="chip ${c===comp?"on":""}" data-c="${esc(c)}">${esc(c)}</button>`).join("")+
    `<button class="chip ${onlyNew?"on":""}" id="nw">New today</button><span class="sp"></span>`+
    `<input id="q" placeholder="Search copy, hook, style…" value="${esc(q)}">`+
    `<select id="s"><option value="rank">Sort: score</option><option value="days">Sort: days running</option><option value="variants">Sort: variants</option><option value="ugc">Sort: UGC confidence</option></select>`;
  document.querySelectorAll("[data-c]").forEach(b=>b.onclick=()=>{comp=b.dataset.c;bar();grid()});
  document.getElementById("nw").onclick=()=>{onlyNew=!onlyNew;bar();grid()};
  const qi=document.getElementById("q"); qi.oninput=()=>{q=qi.value;grid()};
  const s=document.getElementById("s"); s.value=sort; s.onchange=()=>{sort=s.value;grid()};
}
function delta(a){
  if (a.is_new) return `<span class="delta nw">NEW</span>`;
  if (a.prev_rank==null || a.prev_rank===a.rank) return "";
  const d=a.prev_rank-a.rank; return `<span class="delta ${d>0?"up":"down"}">${d>0?"▲":"▼"} ${Math.abs(d)}</span>`;
}
function card(a){
  const media = a.thumb_url ? `<img loading="lazy" referrerpolicy="no-referrer" src="${esc(a.thumb_url)}" alt="">` : `<div class="ph">No preview — open in Ad Library</div>`;
  return `<article class="card"><div class="media" data-v="${esc(a.video_url||"")}" data-l="${esc(a.library_url)}">${media}
    ${a.video_url?'<div class="play"><i></i></div>':""}<span class="rank">#${a.rank}</span>${delta(a)}</div>
  <div class="body"><div class="top"><div><div class="comp">${esc(a.competitor)}</div><div class="page">${esc(a.page_name)}</div></div><div class="score">${a.score}</div></div>
  <div class="meter"><div style="width:${a.score}%"></div></div>
  <div class="stats"><div><b>${a.days_running??"–"}d</b><span>running</span></div><div><b>${a.variants}</b><span>variants</span></div><div><b>${Math.round(a.ugc_score*100)}%</b><span>UGC</span></div></div>
  ${a.style?`<div><span class="tag">${esc(a.style)}</span></div>`:""}
  ${a.hook?`<div class="hook"><em>Hook:</em> ${esc(a.hook)}</div>`:""}
  <div class="copy">${esc(a.body)}</div>
  <div class="foot"><span>${(a.platforms||[]).map(p=>({FACEBOOK:"FB",INSTAGRAM:"IG",MESSENGER:"Messenger",AUDIENCE_NETWORK:"Audience Net",THREADS:"Threads"}[p]||p)).join(" · ")}</span><a href="${esc(a.library_url)}" target="_blank" rel="noopener">Ad Library ↗</a></div>
  </div></article>`;
}
function grid(){
  let xs = D.ads.filter(a => (comp==="All"||a.competitor===comp) && (!onlyNew||a.is_new));
  if (q) { const t=q.toLowerCase(); xs=xs.filter(a=>[a.body,a.hook,a.style,a.title,a.page_name].join(" ").toLowerCase().includes(t)); }
  const key={rank:a=>a.rank,days:a=>-(a.days_running||0),variants:a=>-a.variants,ugc:a=>-a.ugc_score}[sort];
  xs.sort((a,b)=>key(a)-key(b));
  const g=document.getElementById("grid");
  g.innerHTML = xs.length ? xs.map(card).join("") : `<div class="empty">No ads match.</div>`;
  g.querySelectorAll(".media").forEach(m=>m.onclick=()=>{
    if (!m.dataset.v) { window.open(m.dataset.l,"_blank"); return; }
    m.innerHTML=`<video src="${esc(m.dataset.v)}" referrerpolicy="no-referrer" controls autoplay playsinline></video>`; m.onclick=null;
    // video links expire after a few days; fall back to the ad's Ad Library page
    m.querySelector("video").onerror=()=>{ m.innerHTML=`<a class="ph" href="${esc(m.dataset.l)}" target="_blank" rel="noopener">Video expired. Open in Ad Library</a>`; };
  });
}
kpis(); bar(); grid();
</script></body></html>"""


def render(ranked: list[dict], meta: dict, cfg: dict) -> str:
    ads = [{k: (str(v) if k == "start_date" else v) for k, v in a.items()} for a in ranked]
    data = {"ads": ads, **meta, "weights": cfg["ranking"]["weights"]}
    blob = json.dumps(data, default=str).replace("</", "<\\/")
    method = ("Claude reads each video's thumbnail and copy (cached per ad)"
              if meta.get("claude") else "text heuristic on ad copy (set ANTHROPIC_API_KEY for visual checks)")
    html = (TEMPLATE.replace("__TITLE__", cfg["dashboard"]["title"])
            .replace("__METHOD__", method).replace("__DATA__", blob))
    out = Path(cfg["dashboard"]["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return str(out)
