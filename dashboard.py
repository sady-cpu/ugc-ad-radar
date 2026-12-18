"""Render the ranked ads into one self-contained HTML dashboard (edit the look here).

Design assets live in design/ (tokens, motion, trophies, icons, backgrounds) and are
inlined at render time, so the published page is a single file.
"""
from __future__ import annotations

import base64
import json
from html import escape
import re
from pathlib import Path

DESIGN = Path(__file__).resolve().parent / "design"


def _read(rel: str) -> str:
    p = DESIGN / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _svg(rel: str) -> str:
    s = _read(rel)
    s = re.sub(r"<title[^>]*>.*?</title>", "", s, flags=re.S)
    return re.sub(r"\s*\n\s*", " ", s).strip()


def _data_uri(rel: str, mime: str) -> str:
    p = DESIGN / rel
    if not p.exists():
        return ""
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def _assets() -> dict:
    icons = {p.stem: _svg(f"icons/{p.name}") for p in sorted((DESIGN / "icons").glob("*.svg"))}
    trophies = {k: _svg(f"trophies/{k}.svg") for k in ("gold", "silver", "bronze")}
    return {
        "tokens": _read("tokens.css"),
        "motion": _read("motion.css"),
        "mesh": _data_uri("backgrounds/mesh.svg", "image/svg+xml"),
        "noise": _data_uri("backgrounds/noise.png", "image/png"),
        "icons": icons,
        "trophies": trophies,
        "logo": _svg("brand/logo-dark.svg").replace('aria-labelledby="title"', 'aria-label="AdRadar"'),
        "mark": _svg("brand/icon-dark.svg").replace('role="img" aria-labelledby="title"', 'aria-hidden="true"'),
        "favicon": _data_uri("brand/icon-dark.svg", "image/svg+xml"),
    }


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#090c11">
<title>__TITLE__ · Ad leaderboard</title>
<link rel="icon" type="image/svg+xml" href="__FAVICON__">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
__TOKENS__
__MOTION__
*{box-sizing:border-box;margin:0}
html{background:var(--color-base);overflow-x:clip}
body{overflow-x:clip}
body{font:14px/1.5 var(--font-sans);color:var(--color-text);min-height:100vh;-webkit-font-smoothing:antialiased;
  background:var(--color-base) url("__MESH__") center top/cover fixed no-repeat;font-feature-settings:"cv11","ss01"}
body::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;background:url("__NOISE__");opacity:.045;mix-blend-mode:overlay}
.wrap{position:relative;z-index:1;max-width:1240px;margin:0 auto;padding:28px 32px 64px}
button{font:inherit;color:inherit;background:none;border:0;cursor:pointer}
a{color:inherit;text-decoration:none}
.mono{font-family:var(--font-mono);font-variant-numeric:tabular-nums}
.ico{width:16px;height:16px;display:inline-block;flex:none}.ico svg{width:100%;height:100%;display:block}

/* glass */
.glass{background:var(--glass-fill);border:1px solid var(--glass-border);box-shadow:var(--shadow-inset),var(--shadow-md);
  -webkit-backdrop-filter:blur(var(--blur-md)) saturate(var(--saturation-glass));backdrop-filter:blur(var(--blur-md)) saturate(var(--saturation-glass));
  position:relative}
.glass::before{content:"";position:absolute;inset:0;border-radius:inherit;background:var(--glass-refraction);pointer-events:none}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.glass{background:var(--glass-fallback)}}

/* top bar */
.top{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:36px}
.brand{display:flex;align-items:center;gap:12px}
.tabs{display:flex;gap:2px;padding:3px;border-radius:var(--radius-pill);margin-right:auto;margin-left:20px}
.tabs a{padding:7px 14px;border-radius:var(--radius-pill);font-size:13px;color:var(--color-muted);text-decoration:none;white-space:nowrap;transition:all var(--duration-base) var(--ease-out)}
.tabs a:hover{color:var(--color-text)}
.tabs a.on{background:var(--color-accent-soft);color:var(--color-accent)}
@media (max-width:560px){.tabs{margin-left:8px}.tabs a{padding:6px 10px}}
.brand svg{height:34px;width:auto;display:block}
.brand em{font:500 11px/1 var(--font-mono);font-style:normal;letter-spacing:.08em;color:var(--color-faint);padding:5px 8px;border-radius:var(--radius-pill);border:1px solid var(--glass-border)}
.hero{position:relative}
.heromark{position:absolute;right:-40px;top:-70px;width:360px;height:360px;opacity:.055;pointer-events:none;z-index:-1;
  animation:sweep 60s linear infinite;filter:blur(.3px)}
.heromark svg{width:100%;height:100%}
@keyframes sweep{to{transform:rotate(360deg)}}
.fmark{display:inline-flex;align-items:center;gap:8px}.fmark svg{width:16px;height:16px}
.live{display:flex;align-items:center;gap:8px;color:var(--color-muted);font-size:12.5px;padding:7px 12px;border-radius:var(--radius-pill)}
.live b{width:7px;height:7px;border-radius:50%;background:var(--color-accent);box-shadow:0 0 0 0 rgb(169 228 212/.5);animation:live 2.4s var(--ease-out) infinite}
@keyframes live{0%{box-shadow:0 0 0 0 rgb(169 228 212/.45)}70%,100%{box-shadow:0 0 0 7px rgb(169 228 212/0)}}

/* hero */
.eyebrow{font:600 11px/1 var(--font-sans);letter-spacing:.16em;text-transform:uppercase;color:var(--color-accent);margin-bottom:12px}
h1{font-size:clamp(28px,4vw,40px);line-height:1.08;font-weight:650;letter-spacing:-.035em}
.lede{color:var(--color-muted);margin-top:10px;max-width:560px}

/* kpis */
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:30px 0 40px}
.kpi{border-radius:var(--radius-lg);padding:18px 20px}
.kpi .l{display:flex;align-items:center;gap:8px;color:var(--color-muted);font-size:12.5px}
.kpi .v{font:500 28px/1.1 var(--font-mono);letter-spacing:-.03em;margin-top:12px;display:flex;align-items:baseline;gap:10px}
.kpi .v small{font-size:12px;color:var(--color-accent);letter-spacing:0}
.share{display:flex;height:6px;border-radius:var(--radius-pill);overflow:hidden;margin-top:16px;gap:2px}
.share span{display:block;height:100%;border-radius:2px}
.legend{display:flex;flex-wrap:wrap;gap:4px 12px;margin-top:9px;font-size:11.5px;color:var(--color-muted)}
.legend i{display:inline-block;width:7px;height:7px;border-radius:2px;margin-right:5px}

/* controls */
.controls{position:sticky;top:12px;z-index:20;display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:8px;border-radius:var(--radius-xl);margin-bottom:34px}
.seg{display:flex;gap:2px;padding:3px;border-radius:var(--radius-pill);background:rgb(0 0 0/.22);border:1px solid var(--glass-border);overflow-x:auto;max-width:100%}
.seg button{padding:7px 14px;border-radius:var(--radius-pill);font-size:13px;color:var(--color-muted);white-space:nowrap;transition:all var(--duration-base) var(--ease-out)}
.seg button:hover{color:var(--color-text)}
.seg button.on{background:var(--glass-fill-hover);color:var(--color-text);box-shadow:var(--shadow-inset),var(--shadow-sm)}
.pill{display:flex;align-items:center;gap:8px;padding:8px 14px;border-radius:var(--radius-pill);border:1px solid var(--glass-border);background:rgb(0 0 0/.16);color:var(--color-muted);font-size:13px;transition:all var(--duration-base) var(--ease-out)}
.pill:hover,.pill:focus-within{border-color:var(--glass-border-strong);color:var(--color-text)}
.pill.on{border-color:rgb(169 228 212/.4);color:var(--color-accent);background:var(--color-accent-soft)}
.pill input,.pill select{background:none;border:0;outline:0;color:var(--color-text);font:inherit;min-width:0}
.pill input{width:180px}.pill input::placeholder{color:var(--color-faint)}
.pill select{appearance:none;cursor:pointer;padding-right:4px}.pill select option{background:#131922}
.grow{flex:1}
:focus-visible{outline:none;box-shadow:var(--shadow-focus)}

/* section heads */
.sh{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin:0 0 18px}
.sh h2{font-size:20px;font-weight:600;letter-spacing:-.02em}
.sh p{color:var(--color-faint);font-size:12.5px}

/* podium */
.podium{display:grid;grid-template-columns:1fr 1.08fr 1fr;gap:18px;align-items:end;margin-bottom:48px}
.pcard{border-radius:var(--radius-xl);padding:14px;display:flex;flex-direction:column;gap:14px}
.pcard.g1{padding-bottom:18px;box-shadow:var(--shadow-inset),var(--shadow-lg),0 0 0 1px rgb(228 189 117/.18),0 30px 80px -30px rgb(228 189 117/.25)}
.phead{display:flex;align-items:center;gap:10px;padding:2px 4px 0}
.troph{width:44px;height:44px;flex:none;border-radius:12px}
.g1 .troph{width:54px;height:54px}
.troph svg{width:100%;height:100%;display:block}
.place{font:600 12px/1 var(--font-mono);letter-spacing:.08em}
.g1 .place{color:var(--rank-gold)}.g2 .place{color:var(--rank-silver)}.g3 .place{color:var(--rank-bronze)}
.phead .move{margin-left:auto}
.media{position:relative;border-radius:var(--radius-lg);overflow:hidden;background:#0d1117;aspect-ratio:4/5;cursor:pointer;border:1px solid var(--glass-border)}
.g1 .media{aspect-ratio:4/4.6}
.media img{width:100%;height:100%;object-fit:cover;display:block;transition:transform 600ms var(--ease-out),filter 600ms var(--ease-out)}
.media:hover img{transform:scale(1.035);filter:brightness(1.06)}
.media .ph{position:absolute;inset:0;display:grid;place-items:center;color:var(--color-faint);font-size:12px}
.playb{position:absolute;inset:0;display:grid;place-items:center}
.playb span{width:52px;height:52px;border-radius:50%;display:grid;place-items:center;background:rgb(12 16 22/.45);border:1px solid rgb(255 255 255/.22);
  -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);color:#fff;transition:transform var(--duration-base) var(--ease-out)}
.playb .ico{width:20px;height:20px;margin-left:3px}
.media:hover .playb span{transform:scale(1.08)}
.chip{position:absolute;left:10px;bottom:10px;font:500 11px/1 var(--font-mono);padding:6px 8px;border-radius:8px;background:rgb(9 12 17/.6);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);border:1px solid rgb(255 255 255/.12)}
.chip.r{left:auto;right:10px}
.pmeta{padding:0 4px;display:flex;flex-direction:column;gap:6px;min-width:0}
.who{display:flex;align-items:center;justify-content:space-between;gap:8px;color:var(--color-muted);font-size:12.5px}
.who a{color:var(--color-faint);display:flex}.who a:hover{color:var(--color-accent)}
.cap{font-weight:550;font-size:14.5px;line-height:1.35;letter-spacing:-.01em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.7em}
.pfoot{display:flex;align-items:flex-end;justify-content:space-between;gap:10px;border-top:1px solid var(--glass-border);padding:12px 4px 0}
.score small{display:block;font-size:11px;color:var(--color-faint);margin-bottom:3px}
.score b{font:500 26px/1 var(--font-mono);letter-spacing:-.03em}
.g1 .score b{font-size:32px;color:var(--rank-gold)}
/* score breakdown: hover on desktop, tap on touch */
.sb{appearance:none;background:none;border:0;color:inherit;font:inherit;position:relative;cursor:help;text-align:left;border-radius:10px;padding:4px 6px;margin:-4px -6px;transition:background var(--duration-fast)}
.sb:hover,.sb:focus-visible,.sb.open{background:rgb(255 255 255/.06);outline:0}
.sb small i{font-style:normal;opacity:.7;margin-left:4px}
.pcard:has(.sb:hover),.pcard:has(.sb.open),.pcard:has(.sb:focus-visible){z-index:20}
.sbpop{position:absolute;left:0;bottom:calc(100% + 10px);width:min(330px,calc(100vw - 48px));padding:14px 14px 12px;border-radius:var(--radius-lg);
  background:rgb(19 25 34/.97);border:1px solid var(--glass-border-strong);box-shadow:var(--shadow-lg);z-index:30;
  opacity:0;visibility:hidden;transform:translateY(4px);transition:opacity var(--duration-fast),transform var(--duration-fast),visibility var(--duration-fast);
  color:var(--color-muted);font:400 12px/1.4 var(--font-sans,inherit);cursor:default}
@media (hover:hover){.sb:hover .sbpop{opacity:1;visibility:visible;transform:none}}
.sb:focus-visible .sbpop,.sb.open .sbpop{opacity:1;visibility:visible;transform:none}
.sbpop h5{font-size:11px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--color-faint);margin:0 0 10px}
.sbpop table{width:100%;border-collapse:collapse;font:500 11.5px/1.3 var(--font-mono)}
.sbpop th{font:500 10px/1 var(--font-mono);color:var(--color-faint);text-align:right;padding:0 0 6px 14px;text-transform:uppercase;letter-spacing:.06em}
.sbpop th:first-child,.sbpop td:first-child{text-align:left;padding-left:0}
.sbpop td{padding:5px 0 5px 14px;text-align:right;border-top:1px solid rgb(255 255 255/.06);color:var(--color-text)}
.sbpop td:first-child{font-family:inherit;color:var(--color-text)}
.sbpop td small{display:block;font-size:10.5px;color:var(--color-faint);margin-top:2px}
.sbpop td.pts{color:var(--color-accent)}
.sbpop tr.tot td{border-top:1px solid var(--glass-border-strong);font-weight:600;padding-top:8px}
.sbpop p{margin:10px 0 0;font-size:11px;color:var(--color-faint);line-height:1.5}
.stats{display:flex;gap:12px;color:var(--color-muted);font:500 12px/1 var(--font-mono)}
.stats span{display:flex;align-items:center;gap:5px}.stats .ico{width:14px;height:14px;color:var(--color-faint)}
.ttag{display:inline-flex;align-items:center;font:500 10.5px/1 var(--font-mono);letter-spacing:.04em;padding:4px 7px;border-radius:6px;border:1px solid var(--glass-border);color:var(--color-muted);background:rgb(0 0 0/.2);white-space:nowrap}
.ttag.t-UGC{color:var(--color-accent);border-color:rgb(169 228 212/.25)}
.ttag.t-Static{color:#9fb6ff;border-color:rgb(159 182 255/.25)}
.ttag.t-Long{color:var(--rank-gold);border-color:rgb(228 189 117/.28)}
.ttags{display:inline-flex;gap:5px;flex-wrap:wrap}
.seg button small{font:500 11px/1 var(--font-mono);color:var(--color-faint);margin-left:6px}
.tag{display:inline-flex;align-self:flex-start;font-size:11px;padding:3px 9px;border-radius:var(--radius-pill);background:var(--color-accent-soft);color:var(--color-accent);border:1px solid rgb(169 228 212/.18)}

/* movement */
.move{display:inline-flex;align-items:center;gap:4px;font:500 11.5px/1 var(--font-mono);padding:5px 8px;border-radius:var(--radius-pill);border:1px solid var(--glass-border);background:rgb(0 0 0/.2);color:var(--color-muted)}
.move .ico{width:13px;height:13px}
.move.up{color:var(--color-accent);border-color:rgb(169 228 212/.25)}
.move.down{color:#f0a3a3;border-color:rgb(240 163 163/.22)}
.move.new{color:var(--rank-gold);border-color:rgb(228 189 117/.3)}

/* ranked list */
.list{display:flex;flex-direction:column;gap:8px}
.row{display:grid;grid-template-columns:44px 64px minmax(0,1fr) 120px 84px 66px 78px 66px 70px 28px;align-items:center;gap:16px;padding:10px 16px 10px 12px;border-radius:var(--radius-lg)}
.rk{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;font:600 13px/1 var(--font-mono);color:#c7d3e0;
  background:linear-gradient(145deg,#34404f,#171e29);border:1px solid rgb(177 196 217/.26);box-shadow:inset 0 1px 0 rgb(255 255 255/.06)}
.thumb{width:64px;height:80px;border-radius:10px;overflow:hidden;position:relative;background:#0d1117;cursor:pointer;border:1px solid var(--glass-border)}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.thumb .chip{display:none;left:4px;bottom:4px;padding:3px 5px;font-size:10px;border-radius:6px}
.thumb .playb span{width:28px;height:28px}.thumb .playb .ico{width:12px;height:12px;margin-left:2px}
.rmain{min-width:0;display:flex;flex-direction:column;gap:4px}
.rmain .who{justify-content:flex-start}
.rmain .cap{font-size:13.5px;-webkit-line-clamp:1;min-height:0}
.cell small{display:block;font-size:11px;color:var(--color-faint);margin-bottom:5px}
.cell b{font:500 14px/1 var(--font-mono);display:flex;align-items:center;gap:6px}
.cell b .ico{width:14px;height:14px;color:var(--color-faint)}
.bar{height:4px;border-radius:2px;background:rgb(255 255 255/.07);overflow:hidden;margin-top:7px}
.bar i{display:block;height:100%;border-radius:2px;background:linear-gradient(90deg,rgb(169 228 212/.5),var(--color-accent))}
.ext{color:var(--color-faint);display:grid;place-items:center}.ext:hover{color:var(--color-accent)}
.more{display:flex;justify-content:center;margin-top:18px}
.empty{padding:56px 20px;text-align:center;color:var(--color-muted);border-radius:var(--radius-xl)}

/* modal */
.scrim{position:fixed;inset:0;z-index:50;display:none;align-items:center;justify-content:center;padding:24px;background:rgb(4 6 9/.62);
  -webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px)}
.scrim.open{display:flex;animation:fade var(--duration-base) var(--ease-out)}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes rise{from{opacity:0;transform:translateY(14px) scale(.985)}to{opacity:1;transform:none}}
.modal{width:min(980px,100%);max-height:calc(100vh - 48px);border-radius:28px;display:grid;grid-template-columns:minmax(0,380px) 1fr;overflow:hidden;
  background:var(--glass-fill-raised);animation:rise var(--duration-enter) var(--ease-out)}
.mplayer{background:#000;display:flex;align-items:center;justify-content:center;min-height:420px}
.mplayer video,.mplayer img{width:100%;height:100%;max-height:calc(100vh - 48px);object-fit:contain;display:block}
.mplayer .ph{color:var(--color-muted);padding:24px;text-align:center;display:flex;flex-direction:column;gap:12px;align-items:center}
.mside{padding:26px;overflow:auto;display:flex;flex-direction:column;gap:18px}
.mtop{display:flex;align-items:center;gap:12px}
.mtop .troph{width:40px;height:40px}
.mtop .x{margin-left:auto;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;border:1px solid var(--glass-border);color:var(--color-muted);font-size:18px;line-height:1}
.mtop .x:hover{color:var(--color-text);border-color:var(--glass-border-strong)}
.mscore{display:flex;align-items:flex-end;gap:14px}
.mscore b{font:500 44px/1 var(--font-mono);letter-spacing:-.04em}
.mscore span{color:var(--color-muted);font-size:12.5px;padding-bottom:6px}
.why h4,.mcopy h4{font-size:11px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--color-faint);margin-bottom:10px}
.sig{display:grid;grid-template-columns:96px 1fr 40px;align-items:center;gap:12px;font-size:12.5px;color:var(--color-muted);margin-bottom:9px}
.sig .bar{margin:0;height:6px}.sig em{font:500 12px/1 var(--font-mono);font-style:normal;text-align:right;color:var(--color-text)}
.mstats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.mstats div{padding:10px 12px;border-radius:12px;background:rgb(0 0 0/.18);border:1px solid var(--glass-border)}
.mstats small{display:block;font-size:11px;color:var(--color-faint)}.mstats b{font:500 15px/1.6 var(--font-mono)}
.mcopy p{color:var(--color-muted);font-size:13px;white-space:pre-line;max-height:140px;overflow:auto}
.hook{font-size:15px;font-weight:550;letter-spacing:-.01em}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 16px;border-radius:var(--radius-pill);font-weight:550;font-size:13px;
  background:var(--color-accent);color:var(--color-accent-ink);transition:filter var(--duration-fast)}
.btn:hover{filter:brightness(1.07)}.btn .ico{width:15px;height:15px}
.btn.ghost{background:rgb(255 255 255/.06);color:var(--color-text);border:1px solid var(--glass-border)}
/* Recreate (static podium ads) */
.rcb{position:absolute;top:10px;right:10px;z-index:2;display:inline-flex;align-items:center;gap:6px;padding:7px 11px;border-radius:var(--radius-pill);
  font:600 12px/1 var(--font-sans,inherit);color:var(--color-accent-ink);background:var(--color-accent);box-shadow:0 6px 18px -6px rgb(0 0 0/.6);
  transition:filter var(--duration-fast),transform var(--duration-fast)}
.rcb:hover{filter:brightness(1.08);transform:translateY(-1px)}
.rcprompt{width:100%;min-height:300px;resize:vertical;padding:14px;border-radius:var(--radius-md);background:rgb(0 0 0/.28);border:1px solid var(--glass-border);
  color:var(--color-text);font:400 12.5px/1.55 var(--font-mono);outline:0}
.rcrow{display:flex;gap:8px;flex-wrap:wrap}
.rcnote{font-size:12px;color:var(--color-faint);line-height:1.5}

details.how{margin-top:44px;color:var(--color-faint);font-size:12.5px;border-radius:var(--radius-lg);padding:14px 18px}
details.how summary{cursor:pointer;color:var(--color-muted)}details.how p{margin-top:10px;line-height:1.7}
footer{margin-top:22px;display:flex;justify-content:space-between;color:var(--color-faint);font-size:12px}

@media (max-width:1060px){
  .row{grid-template-columns:40px 56px minmax(0,1fr) 100px 70px 60px 64px 28px}
  .row .c-ugc,.row .c-move{display:none}
}
@media (max-width:860px){
  .wrap{padding:20px 16px 48px}
  .kpis{grid-template-columns:1fr 1fr}
  .podium{grid-template-columns:1fr;align-items:stretch}
  .podium .g1{order:-1}
  .row{grid-template-columns:40px 56px minmax(0,1fr) 64px;gap:12px}
  .row .c-days,.row .c-len,.row .c-var,.row .ext{display:none}
  .thumb .chip{display:block}
  .row .c-score small{display:none}
  .modal{grid-template-columns:1fr;overflow:auto}
  .mplayer{min-height:0;max-height:58vh}
  .pill input{width:120px}
  .controls{position:static}
}
@media (max-width:860px){.heromark{width:220px;height:220px;right:-60px;top:-40px}.brand svg{height:28px}}
@media (prefers-reduced-motion:reduce){.heromark{animation:none}.live b{animation:none}.media img,.scrim.open,.modal{animation:none;transition:none}}
</style></head><body>
<div class="wrap">
  <div class="top">
    <div class="brand">__LOGO__<em>INTERNAL</em></div>
    __TABS__
    <div class="live glass" id="live"><b></b><span></span></div>
  </div>

  <div class="hero"><div class="heromark">__MARK__</div>
  <div class="eyebrow">__EYEBROW__</div>
  <h1>__H1__</h1>
  <p class="lede">__LEDE__</p></div>

  <section class="kpis" id="kpis"></section>

  <div class="controls glass" id="controls"></div>

  <div class="sh"><h2>The podium</h2><p id="podsub"></p></div>
  <section class="podium" id="podium"></section>

  <div class="sh"><h2>All ranked ads</h2><p id="listsub"></p></div>
  <section class="list" id="list"></section>
  <div class="more" id="more"></div>

  <details class="how glass"><summary>How the score works</summary>
  <p>Meta doesn't publish spend or impressions for commercial ads, so performance is inferred from what advertisers do with winners.
  Each signal is a 0–1 percentile among all of today's ads, weighted <span id="w"></span>.
  <b>Impressions</b>: position in Meta's "sort by total impressions" list for that competitor. <b>Longevity</b>: days running; losers get switched off fast.
  <b>Variants</b>: how many ads reuse this creative; duplication means it's being scaled. <b>Placements</b>: Meta surfaces it runs on.
  The __TOPN__ best of each type are kept. <b>Static</b>: image, carousel and catalogue ads. <b>UGC</b>: videos that look creator-shot. <b>Produced</b>: other videos.
  <b>Long form</b>: videos __LONG__ seconds or longer, whether UGC or produced. UGC detection: __METHOD__.</p></details>
  <footer><span class="fmark">__MARK__<span id="foot"></span></span><span>Updates daily · 6:17 am AT</span></footer>
</div>

<div class="scrim" id="scrim" role="dialog" aria-modal="true" aria-label="Ad details"><div class="modal glass" id="modal"></div></div>

<script>
const D = __DATA__;
const ICONS = __ICONS__;
const TROPHY = __TROPHIES__;
const COLORS = ["#a9e4d4","#e4bd75","#9fb6ff","#d6a089","#c6a8f0","#8fd0e8","#f0a3a3"];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const ico = n => `<span class="ico">${ICONS[n]||""}</span>`;
const fmt = n => (Math.round(n*10)/10).toFixed(1);
const PLAT = {FACEBOOK:"Facebook",INSTAGRAM:"Instagram",MESSENGER:"Messenger",AUDIENCE_NETWORK:"Audience Network",THREADS:"Threads"};
const comps = [...new Set(D.ads.map(a=>a.competitor))];
const color = c => COLORS[comps.indexOf(c) % COLORS.length];
let st = {type:"All", comp:"All", q:"", sort:"rank", onlyNew:false, shown:24};
const TYPES = ["UGC","Long form","Static","Produced"];
const types = a => a.ad_types || ["UGC"];
const isVid = a => !types(a).includes("Static");
const dur = s => s ? `${Math.floor(s/60)}:${String(Math.round(s%60)).padStart(2,"0")}` : "";
const ttags = a => `<span class="ttags">${types(a).map(t=>`<span class="ttag t-${t.split(" ")[0]}">${t==="Long form"&&a.duration?"LONG "+dur(a.duration):t.toUpperCase()}</span>`).join("")}</span>`;
const pctUgc = a => a.ugc_score==null ? "–" : Math.round(a.ugc_score*100)+"%";
const SIGL = {impressions:"Impressions",longevity:"Longevity",variants:"Variants",placements:"Placements",reach:"EU reach"};
function sigRaw(a,k){
  if(k==="impressions") return a.impression_pos!=null&&a.list_size?`#${a.impression_pos+1} of ${a.list_size} by impressions`:"";
  if(k==="longevity") return `${a.days_running??"–"} days live`;
  if(k==="variants") return `${a.variants} ad${a.variants===1?"":"s"} use this creative`;
  if(k==="placements") return `${(a.platforms||[]).length} placements`;
  if(k==="reach") return a.eu_reach?`${a.eu_reach.toLocaleString()} EU reach`:"";
  return "";
}
function breakdown(a){
  const sig=a.signals||{}, keys=Object.keys(D.weights).filter(k=>k in sig&&D.weights[k]>0);
  const wsum=keys.reduce((t,k)=>t+D.weights[k],0)||1;
  const rows=keys.map(k=>{const w=D.weights[k]/wsum, pts=100*sig[k]*w; return {k,w,pts};});
  const total=rows.reduce((t,r)=>t+r.pts,0);
  const skipped=Object.keys(D.weights).filter(k=>!(k in sig)&&D.weights[k]>0).map(k=>SIGL[k]||k);
  return `<div class="sbpop" role="tooltip"><h5>How this score is built</h5>
    <table><tr><th>Signal</th><th>Pctl</th><th>Weight</th><th>Pts</th></tr>
    ${rows.map(r=>`<tr><td>${SIGL[r.k]||r.k}<small>${esc(sigRaw(a,r.k))}</small></td><td>${Math.round(sig[r.k]*100)}</td><td>${Math.round(r.w*100)}%</td><td class="pts">${fmt(r.pts)}</td></tr>`).join("")}
    <tr class="tot"><td>Score</td><td></td><td></td><td class="pts">${fmt(total)}</td></tr></table>
    <p>Pctl = how this ad compares with all ${D.scanned||""} ads scanned today (100 = best); impressions is ranked within ${esc(a.competitor)}'s own list. Points = pctl × weight.${skipped.length?` Not available, so left out and the other weights scaled up: ${skipped.join(", ")}.`:""}</p></div>`;
}

document.querySelectorAll("[data-i]").forEach(e=>e.innerHTML=ICONS[e.dataset.i]||"");
(function live(){
  const d = new Date(D.run_date+"T12:00:00");
  document.querySelector("#live span").textContent = "Updated " + d.toLocaleDateString(undefined,{month:"short",day:"numeric"});
  document.getElementById("w").textContent = Object.entries(D.weights).filter(([k,v])=>v>0).map(([k,v])=>`${k} ${Math.round(v*100)}%`).join(" · ");
  document.getElementById("foot").textContent = `${D.ads.length} ranked of ${D.scanned} ads scanned · source: ${D.source}`;
})();

function kpis(){
  const nNew = D.ads.filter(a=>a.is_new).length;
  const longest = Math.max(0,...D.ads.map(a=>a.days_running||0));
  const top10 = D.ads.slice(0,10), lead = comps.map(c=>[c,top10.filter(a=>a.competitor===c).length]).sort((a,b)=>b[1]-a[1])[0]||["–",0];
  const by = comps.map(c=>[c,D.ads.filter(a=>a.competitor===c).length]).sort((a,b)=>b[1]-a[1]);
  const tot = D.ads.length||1;
  document.getElementById("kpis").innerHTML = `
   <div class="kpi glass motion-enter" style="--stagger-index:0"><div class="l">${ico("eye")}Ads ranked</div>
     <div class="v">${D.ads.length}<small>${nNew?"+"+nNew+" new":""}</small></div>
     <div class="share">${by.map(([c,k])=>`<span style="width:${k/tot*100}%;background:${color(c)}"></span>`).join("")}</div>
     <div class="legend">${by.map(([c,k])=>`<span><i style="background:${color(c)}"></i>${esc(c)} ${k}</span>`).join("")}</div></div>
   <div class="kpi glass motion-enter" style="--stagger-index:1"><div class="l">${ico("layers")}Ads scanned</div><div class="v">${D.scanned}</div>
     <div class="legend" style="margin-top:12px">Ranked: ${TYPES.map(t=>`${D.ads.filter(a=>types(a).includes(t)).length} ${t.toLowerCase()}`).join(" · ")}</div></div>
   <div class="kpi glass motion-enter" style="--stagger-index:2"><div class="l">${ico("clock")}Longest-running ad</div><div class="v">${longest}<small style="color:var(--color-muted)">days</small></div></div>
   <div class="kpi glass motion-enter" style="--stagger-index:3"><div class="l">${ico("rank-up")}Owns the top 10</div><div class="v" style="font-family:var(--font-sans);font-weight:600;font-size:22px;letter-spacing:-.02em">${esc(lead[0])}</div>
     <div class="legend" style="margin-top:8px">${lead[1]} of the top 10 ads</div></div>`;
}

function controls(){
  const n = t => t==="All" ? D.ads.length : D.ads.filter(a=>types(a).includes(t)).length;
  document.getElementById("controls").innerHTML = `
    <div class="seg" aria-label="Ad type">${["All",...TYPES].map(t=>`<button data-t="${t}" class="${t===st.type?"on":""}">${t==="All"?"All types":t}<small>${n(t)}</small></button>`).join("")}</div>
    <div class="seg" aria-label="Competitor">${["All",...comps].map(c=>`<button data-c="${esc(c)}" class="${c===st.comp?"on":""}">${esc(c)}</button>`).join("")}</div>
    <button class="pill ${st.onlyNew?"on":""}" id="fnew">${ico("new")}New today</button>
    <span class="grow"></span>
    <label class="pill">${ico("search")}<input id="q" placeholder="Search hooks, captions…" value="${esc(st.q)}"></label>
    <label class="pill">${ico("filter")}<select id="sort">
      <option value="rank">Top score</option><option value="days">Longest running</option>
      <option value="variants">Most variants</option><option value="ugc">Most UGC</option><option value="move">Biggest climbers</option></select></label>`;
  document.querySelectorAll("[data-t]").forEach(b=>b.onclick=()=>{st.type=b.dataset.t;st.shown=24;controls();render()});
  document.querySelectorAll("[data-c]").forEach(b=>b.onclick=()=>{st.comp=b.dataset.c;st.shown=24;controls();render()});
  document.getElementById("fnew").onclick=()=>{st.onlyNew=!st.onlyNew;controls();render()};
  const q=document.getElementById("q"); q.oninput=()=>{st.q=q.value;st.shown=24;render()};
  const s=document.getElementById("sort"); s.value=st.sort; s.onchange=()=>{st.sort=s.value;render()};
}

function moveChip(a){
  if (a.is_new) return `<span class="move new">${ico("new")}NEW</span>`;
  if (a.prev_rank==null) return "";
  if (a.prev_rank===a.rank) return `<span class="move">=</span>`;
  const d=a.prev_rank-a.rank;
  return d>0?`<span class="move up">${ico("rank-up")}+${d}</span>`:`<span class="move down">${ico("rank-down")}${d}</span>`;
}
function media(a, cls){
  const img = a.thumb_url ? `<img loading="lazy" referrerpolicy="no-referrer" src="${esc(a.thumb_url)}" alt="" onerror="this.remove()">` : "";
  const play = isVid(a) ? `<div class="playb"><span>${ico("play")}</span></div>` : "";
  const chips = cls==="media" ? `<span class="chip">${a.days_running??"–"}d live</span>${a.duration?`<span class="chip r">${dur(a.duration)}</span>`:""}`
    : (isVid(a) && a.duration ? `<span class="chip">${dur(a.duration)}</span>` : "");
  return `<div class="${cls}" data-open="${esc(a.ad_id)}">${img}<div class="ph"></div>${play}${chips}</div>`;
}
const caption = a => a.hook || a.body || a.title || "Untitled ad";

function view(){
  let xs = D.ads.filter(a=>(st.type==="All"||types(a).includes(st.type))&&(st.comp==="All"||a.competitor===st.comp)&&(!st.onlyNew||a.is_new));
  if (st.q){ const t=st.q.toLowerCase(); xs=xs.filter(a=>[a.body,a.hook,a.style,a.title,a.page_name,a.competitor].join(" ").toLowerCase().includes(t)); }
  const mv=a=>a.is_new?999:(a.prev_rank==null?0:a.prev_rank-a.rank);
  const key={rank:a=>a.rank,days:a=>-(a.days_running||0),variants:a=>-a.variants,ugc:a=>-(a.ugc_score??-1),move:a=>-mv(a)}[st.sort];
  return xs.slice().sort((a,b)=>key(a)-key(b)||a.rank-b.rank);
}

function podium(xs){
  const top=xs.slice(0,3), order=[1,0,2], names=["GOLD","SILVER","BRONZE"], t=["gold","silver","bronze"];
  const what = st.type==="All" ? "ads" : st.type==="Static" ? "static ads" : st.type==="Produced" ? "produced videos" : st.type==="Long form" ? "long-form ads" : st.type+" ads";
  document.getElementById("podsub").textContent = top.length ? `Top 3 ${what} ${st.comp==="All"?"across all competitors":"for "+st.comp}` : "";
  document.getElementById("podium").innerHTML = top.length ? order.filter(i=>top[i]).map((i,k)=>{const a=top[i];return `
   <div class="motion-enter" style="--stagger-index:${k}"><article class="pcard glass motion-lift g${i+1}">
     <div class="phead"><div class="troph motion-shimmer">${TROPHY[t[i]]}</div>
       <div><div class="place">#0${i+1} ${names[i]}</div><div style="font-size:11.5px;color:var(--color-faint);margin-top:4px">${esc(a.competitor)}</div></div>${moveChip(a)}</div>
     <div style="position:relative">${media(a,"media")}${D.page!=="own"&&types(a).includes("Static")?`<button type="button" class="rcb" data-rc="${esc(a.ad_id)}">✦ Recreate</button>`:""}</div>
     <div class="pmeta"><div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">${ttags(a)}${a.style?`<span class="tag">${esc(a.style)}</span>`:""}</div><div class="cap">${esc(caption(a))}</div></div>
     <div class="pfoot"><button type="button" class="score sb" aria-label="Score ${fmt(a.score)}, show how it is calculated"><small>Score<i>ⓘ</i></small><b>${fmt(a.score)}</b>${breakdown(a)}</button>
       <div class="stats"><span title="Days running">${ico("clock")}${a.days_running??"–"}d</span><span title="Variants">${ico("layers")}${a.variants}</span>${a.ugc_score==null?"":`<span title="UGC confidence">${ico("eye")}${pctUgc(a)}</span>`}</div></div>
   </article></div>`}).join("") : `<div class="empty glass" style="grid-column:1/-1">No ads match these filters.</div>`;
}

function list(xs){
  const rest=xs.slice(3), shown=rest.slice(0,st.shown);
  document.getElementById("listsub").textContent = rest.length ? `${rest.length} more` : "";
  document.getElementById("list").innerHTML = shown.map((a,k)=>`
    <div class="motion-enter" style="--stagger-index:${Math.min(k,12)}"><article class="row glass motion-lift">
      <div class="rk">${String(xs.indexOf(a)+1).padStart(2,"0")}</div>
      ${media(a,"thumb")}
      <div class="rmain"><div class="who"><span style="color:${color(a.competitor)}">●</span>&nbsp;${esc(a.competitor)}<span style="margin-left:8px">${ttags(a)}</span>${a.style?`<span class="tag" style="margin-left:6px">${esc(a.style)}</span>`:""}</div><div class="cap">${esc(caption(a))}</div></div>
      <div class="cell c-score"><small>Score</small><b>${fmt(a.score)}</b><div class="bar"><i style="width:${a.score}%"></i></div></div>
      <div class="cell c-days"><small>Running</small><b>${ico("clock")}${a.days_running??"–"}d</b></div>
      <div class="cell c-len"><small>Length</small><b>${isVid(a)?(dur(a.duration)||"–"):"img"}</b></div>
      <div class="cell c-var"><small>Variants</small><b>${ico("layers")}${a.variants}</b></div>
      <div class="cell c-ugc"><small>UGC</small><b>${pctUgc(a)}</b></div>
      <div class="c-move">${moveChip(a)}</div>
      <a class="ext" href="${esc(a.library_url)}" target="_blank" rel="noopener" title="Open in Ad Library">${ico("external-link")}</a>
    </article></div>`).join("") || (xs.length>3||!xs.length?"":`<div class="empty glass">Only the podium matches.</div>`);
  document.getElementById("more").innerHTML = rest.length>st.shown?`<button class="pill" id="mb">Show ${Math.min(24,rest.length-st.shown)} more</button>`:"";
  const mb=document.getElementById("mb"); if(mb) mb.onclick=()=>{st.shown+=24;render()};
}

function render(){ const xs=view(); podium(xs); list(xs); }

/* modal */
const scrim=document.getElementById("scrim"), modal=document.getElementById("modal");
function openAd(id){
  const a=D.ads.find(x=>x.ad_id===id); if(!a) return;
  const i=view().indexOf(a), t=["gold","silver","bronze"][i];
  const sig=a.signals||{}, labels={impressions:"Impressions",longevity:"Longevity",variants:"Variants",placements:"Placements",reach:"EU reach"};
  const player = a.video_url
    ? `<video src="${esc(a.video_url)}" referrerpolicy="no-referrer" controls autoplay playsinline ${a.thumb_url?`poster="${esc(a.thumb_url)}"`:""}></video>`
    : (a.thumb_url?`<img src="${esc(a.thumb_url)}" referrerpolicy="no-referrer" alt="">`:`<div class="ph">No preview</div>`);
  modal.innerHTML = `
    <div class="mplayer" id="mp">${player}</div>
    <div class="mside">
      <div class="mtop">${t?`<div class="troph">${TROPHY[t]}</div>`:`<div class="rk">${String(i+1).padStart(2,"0")}</div>`}
        <div><div style="font-weight:600">${esc(a.competitor)}</div><div style="font-size:12px;color:var(--color-faint)">${a.page_name&&a.page_name!==a.competitor?esc(a.page_name)+" · ":""}rank #${a.rank} overall</div></div>
        <button class="x" id="mx" aria-label="Close">×</button></div>
      <div class="mscore"><b>${fmt(a.score)}</b><span>performance score</span>${moveChip(a)}</div>
      <div class="why"><h4>Why it ranks here</h4>${Object.keys(labels).filter(k=>k in sig).map(k=>`
        <div class="sig"><span>${labels[k]}</span><div class="bar"><i style="width:${Math.round(sig[k]*100)}%"></i></div><em>${Math.round(sig[k]*100)}</em></div>`).join("")}</div>
      <div class="mstats"><div><small>Running</small><b>${a.days_running??"–"}d</b></div><div><small>Variants</small><b>${a.variants}</b></div>
        <div><small>UGC</small><b>${pctUgc(a)}</b></div><div><small>${isVid(a)?"Length":"Format"}</small><b>${isVid(a)?(dur(a.duration)||"–"):esc((a.display_format||"Image").toLowerCase())}</b></div></div>
      <div>${ttags(a)}</div>
      ${a.hook?`<div class="mcopy"><h4>Hook</h4><div class="hook">“${esc(a.hook)}”</div></div>`:""}
      <div class="mcopy"><h4>Ad copy</h4><p>${esc(a.body||"—")}</p></div>
      <div style="font-size:12px;color:var(--color-faint)">${(a.platforms||[]).map(p=>PLAT[p]||p).join(" · ")}</div>
      <a class="btn" href="${esc(a.library_url)}" target="_blank" rel="noopener">${ico("external-link")}Open in Meta Ad Library</a>
    </div>`;
  const v=modal.querySelector("video");
  if(v) v.onerror=()=>{document.getElementById("mp").innerHTML=`<div class="ph">This video link has expired.<a class="btn" href="${esc(a.library_url)}" target="_blank" rel="noopener">Watch in Ad Library</a></div>`};
  document.getElementById("mx").onclick=closeAd;
  scrim.classList.add("open"); document.body.style.overflow="hidden";
}
const BR = Object.assign({name:"Coverd Packs", usps:[], offers:[], themes:[]}, D.brand||{});
function rcPrompt(a){
  const c=a.competitor, B=BR, pos=n=>/s$/i.test(n)?n+"'":n+"'s", li=xs=>(xs||[]).map(x=>`  - ${x}`).join("\n");
  const copy=(a.body||a.title||"").replace(/\s+/g," ").trim().slice(0,500);
  return `Recreate the attached ad as a ${B.name} static ad.

Goal: keep the FORMAT that's performing, replace everything that belongs to ${c} with ${pos(B.name)} own offers, claims and branding.

KEEP (the format)
- Layout, composition, visual hierarchy, text placement and relative text sizes
- The kind of imagery (e.g. slabbed card in hand, pack art, phone/app screen, reaction shot) and the colour energy
- The hook's structure (bold claim, question, comparison, testimonial, countdown…)

REPLACE (the substance)
1. Offers and product claims. Find every ${c} offer, promo, guarantee, price point, odds or value claim, and every claim about how their product works (buyback, shipping, vaulting, refunds, codes). Remove each one and put the closest ${B.name} parallel in its place, using only what's listed below. If there's no parallel, drop it. Never carry over a ${c} claim or number.
   Typical swaps:
   - Welcome / first-purchase / risk-free offer → our first-pack guarantee
   - Buyback, sell-back, cash-out claims → 100% instant buyback
   - Price points → packs from $1
   - Odds, hit-rate or "big pull" claims → transparent odds, a shot at 1,000x the pack
   - Shipping / vault claims → keep it, ship it home, or sell it back
   - Promo codes → remove (we don't use one)
2. Logos, packaging and brand marks. Remove ${pos(c)} name, logo, pack wrappers and packaging, app screenshots, mascots and brand-specific graphics. Any pack shown becomes a ${B.name} pack. Use ${B.logo||`the ${B.name} logo`} in the same position and size. Any app UI shown should look like ${B.name}, not ${c}.
3. Fonts. Don't reuse ${pos(c)} typeface or any distinctive custom lettering. Set all text in ${B.fonts||"a clean, heavy sans-serif"} at the same sizes and weights${B.colors?`, using our colours: ${B.colors}`:""}.
4. Copy. Rewrite the headline and every line of on-image text for ${B.name}, in the same structure, length and tone.

${B.name.toUpperCase()}
- What it is: ${B.what||""}${B.tagline?`\n- Tagline: ${B.tagline}`:""}
- USPs:
${li(B.usps)}
- Current offers:
${li(B.offers)}
- Themes to lean on:
${li(B.themes)}

Size: 1080×1350 (4:5).
${copy?`\n${pos(c)} ad copy, so you can spot their offers and claims (don't reuse any of it):\n"${copy}"`:""}`;
}
function openRecreate(id){
  const a=D.ads.find(x=>x.ad_id===id); if(!a) return;
  const src=a.img||a.thumb_url||"";
  modal.innerHTML = `
    <div class="mplayer">${src?`<img src="${esc(src)}" referrerpolicy="no-referrer" alt="">`:`<div class="ph">No image saved for this ad.</div>`}</div>
    <div class="mside">
      <div class="mtop"><div><div style="font-weight:600">Recreate for ${esc(BR.name)}</div>
        <div style="font-size:12px;color:var(--color-faint)">${esc(a.competitor)} static · score ${fmt(a.score)}</div></div>
        <button class="x" id="mx" aria-label="Close">×</button></div>
      <div class="rcnote">1. Copy or download the image. 2. Copy the prompt. 3. Paste both into your image tool (ChatGPT, Higgsfield, Figma AI…).</div>
      <div class="rcrow">
        <button type="button" class="btn ghost" id="rcimg"${a.img?"":" disabled"}>Copy image</button>
        ${src?`<a class="btn ghost" href="${esc(src)}" download="${esc(a.competitor.replace(/\W+/g,"-").toLowerCase())}-${esc(a.ad_id)}.jpg" target="_blank" rel="noopener">Download image</a>`:""}
      </div>
      <textarea class="rcprompt" id="rctxt" spellcheck="false">${esc(rcPrompt(a))}</textarea>
      <div class="rcrow"><button type="button" class="btn" id="rccopy">Copy prompt</button></div>
      <div class="rcnote">You can edit the prompt above before copying.</div>
    </div>`;
  const flash=(b,t)=>{const o=b.textContent; b.textContent=t; setTimeout(()=>b.textContent=o,1600);};
  document.getElementById("mx").onclick=closeAd;
  document.getElementById("rccopy").onclick=async e=>{
    const t=document.getElementById("rctxt").value;
    try{ await navigator.clipboard.writeText(t); flash(e.target,"Copied ✓"); }
    catch{ document.getElementById("rctxt").select(); document.execCommand("copy"); flash(e.target,"Copied ✓"); } };
  const ci=document.getElementById("rcimg");
  if(ci&&a.img) ci.onclick=async()=>{
    try{
      const img=new Image(); img.src=a.img; await img.decode();
      const c=document.createElement("canvas"); c.width=img.naturalWidth; c.height=img.naturalHeight; c.getContext("2d").drawImage(img,0,0);
      const blob=await new Promise(r=>c.toBlob(r,"image/png"));
      await navigator.clipboard.write([new ClipboardItem({"image/png":blob})]); flash(ci,"Copied ✓");
    }catch(err){ flash(ci,"Use Download instead"); } };
  scrim.classList.add("open"); document.body.style.overflow="hidden";
}
function closeAd(){ scrim.classList.remove("open"); modal.innerHTML=""; document.body.style.overflow=""; }
scrim.onclick=e=>{ if(e.target===scrim) closeAd(); };
document.addEventListener("keydown",e=>{ if(e.key==="Escape") closeAd(); });
document.addEventListener("click",e=>{
  const sb=e.target.closest(".sb");
  document.querySelectorAll(".sb.open").forEach(x=>{ if(x!==sb) x.classList.remove("open"); });
  if(sb){ if(!e.target.closest(".sbpop")) sb.classList.toggle("open"); return; }
  const rc=e.target.closest("[data-rc]"); if(rc){ openRecreate(rc.dataset.rc); return; }
  const m=e.target.closest("[data-open]"); if(m) openAd(m.dataset.open); });

kpis(); controls(); render();
</script></body></html>"""


def save_static_images(ads: list[dict], out_dir: str, per_group: int = 3) -> None:
    """Keep a small copy of the static ads that can reach a podium (docs/img/<ad_id>.jpg).

    Meta's image links expire within days, and the browser can only copy an image to the
    clipboard when it comes from the dashboard's own site. Only the top `per_group` statics
    overall and per competitor are saved (about a dozen), each shrunk to a 1080-wide JPEG, and
    files for ads that dropped out are deleted, so the repo stays small.
    """
    import io
    import requests
    from PIL import Image
    statics = sorted((a for a in ads if "Static" in (a.get("ad_types") or []) and a.get("thumb_url")),
                     key=lambda a: a["rank"])
    picked, per_comp = {a["ad_id"]: a for a in statics[:per_group]}, {}
    for a in statics:
        if per_comp.get(a["competitor"], 0) < per_group:
            per_comp[a["competitor"]] = per_comp.get(a["competitor"], 0) + 1
            picked[a["ad_id"]] = a
    folder = Path(out_dir) / "img"
    folder.mkdir(parents=True, exist_ok=True)
    keep = set()
    for a in picked.values():
        name = f"{re.sub(r'[^0-9A-Za-z_-]', '', str(a['ad_id']))}.jpg"
        path = folder / name
        if not path.exists():
            try:
                r = requests.get(a["thumb_url"], timeout=20)
                r.raise_for_status()
                im = Image.open(io.BytesIO(r.content)).convert("RGB")
                if im.width > 1080:
                    im = im.resize((1080, round(im.height * 1080 / im.width)), Image.LANCZOS)
                im.save(path, "JPEG", quality=85, optimize=True, progressive=True)
            except Exception:  # expired link or network error: the button falls back to the live link
                continue
        keep.add(name)
        a["img"] = f"img/{name}"
    for f in folder.glob("*.jpg"):
        if f.name not in keep:
            f.unlink()


def render(ranked: list[dict], meta: dict, cfg: dict, page: str = "competitors") -> str:
    ads = [{k: (str(v) if k == "start_date" else v) for k, v in a.items()} for a in ranked]
    data = {"ads": ads, **meta, "weights": cfg["ranking"]["weights"], "page": page, "brand": cfg.get("brand") or {}}
    blob = json.dumps(data, default=str).replace("</", "<\\/")
    method = ("Claude reads each video's thumbnail and copy (cached per ad)"
              if meta.get("claude") else "text heuristic on ad copy (set ANTHROPIC_API_KEY for visual checks)")
    A = _assets()
    js = lambda o: json.dumps(o).replace("</", "<\\/")
    html = (TEMPLATE.replace("__TOKENS__", A["tokens"]).replace("__MOTION__", A["motion"])
            .replace("__MESH__", A["mesh"]).replace("__NOISE__", A["noise"])
            .replace("__ICONS__", js(A["icons"])).replace("__TROPHIES__", js(A["trophies"]))
            .replace("__LOGO__", A["logo"]).replace("__MARK__", A["mark"]).replace("__FAVICON__", A["favicon"])
            .replace("__TITLE__", cfg["dashboard"]["title"])
            .replace("__METHOD__", method)
            .replace("__TOPN__", str(cfg["ranking"]["top_n"]))
            .replace("__LONG__", str(cfg.get("ad_types", {}).get("long_form_seconds", 60))).replace("__DATA__", blob))
    d = cfg["dashboard"]
    comp_file = Path(d["output"]).name
    own_path = d.get("own_output", "docs/ours.html")
    own_file = Path(own_path).name
    own_label = d.get("own_label", "Our ads")
    is_own = page == "own"
    tabs = ""
    if cfg.get("own") and d.get("own_output"):
        on_comp, on_own = ("", ' class="on"') if is_own else (' class="on"', "")
        tabs = (f'<nav class="tabs glass"><a href="{comp_file}"{on_comp}>Competitors</a>'
                f'<a href="{own_file}"{on_own}>{escape(own_label)}</a></nav>')
    if is_own:
        eyebrow, h1 = "Quality check", "Our ads, scored the same way."
        lede = (f"{escape(own_label)}'s own active ads, run through the exact same score as competitors and ranked only "
                "against each other. If the top of this list matches our real top performers in Ads Manager, "
                "the competitor ranking can be trusted.")
    else:
        eyebrow, h1 = "Creative intelligence", "Winning competitor ads, ranked."
        lede = ("The competitor ads Meta is pushing hardest right now: UGC, long-form and static. "
                "Filter by type, study the top three, replicate the hooks.")
    html = (html.replace("__TABS__", tabs).replace("__EYEBROW__", eyebrow).replace("__H1__", h1)
            .replace("__LEDE__", lede))
    out = Path(own_path if is_own else d["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return str(out)
