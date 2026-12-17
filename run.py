"""Daily run: fetch competitor ads -> sort into types (UGC, long form, static, produced)
-> score & rank -> update history -> dashboard.

  python run.py                      # normal daily run
  python run.py --from-json f.json   # re-run on a saved Apify export (no API calls for fetching)
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import date

import yaml

try:  # files inside an adradar/ folder
    from adradar import adtypes, dashboard, rank, sources, ugc
    from adradar.db import DB
except ImportError:  # files uploaded next to run.py
    import adtypes, dashboard, rank, sources, ugc
    from db import DB

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("adradar")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--from-json", help="JSON file: {competitor name: [raw Apify items]}")
    ap.add_argument("--render-only", action="store_true",
                    help="redraw the dashboard from the last saved run (no scraping, no API costs)")
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    today = date.today()
    db = DB(cfg["database"])

    if args.render_only:
        day, ranked, seen = db.latest_ranking()
        if not ranked:
            log.error("No saved run yet; run the full scrape first.")
            sys.exit(1)
        prev = db.previous_ranks(day)
        for a in ranked:
            a["prev_rank"] = prev.get(a["ad_id"])
            a["is_new"] = bool(prev) and a["ad_id"] not in prev
            a.setdefault("ad_types", adtypes.tag(a, cfg))
        comp = rank.rescore([a for a in ranked if not a.get("own")], cfg["ranking"]["weights"])
        own = rank.rescore([a for a in ranked if a.get("own")], cfg["ranking"]["weights"])
        meta = {"run_date": day, "source": cfg["source"], "failures": [],
                "claude": any(a.get("method") == "claude" for a in ranked)}
        dashboard.save_static_images(comp, os.path.dirname(cfg["dashboard"]["output"]) or ".")
        out = dashboard.render(comp, {**meta, "scanned": seen}, cfg)
        log.info("Redrew %s from the %s run (%d ads)", out, day, len(comp))
        if cfg.get("own") and cfg["dashboard"].get("own_output"):
            out = dashboard.render(own, {**meta, "scanned": len(own)}, cfg, page="own")
            log.info("Redrew %s from the %s run (%d ads)", out, day, len(own))
        return

    # 1. fetch
    all_ads, failures = [], []
    saved = json.load(open(args.from_json)) if args.from_json else None
    for comp in cfg["competitors"] + [{**o, "own": True} for o in cfg.get("own") or []]:
        try:
            ads = (sources.normalise_apify(saved.get(comp["name"], []), comp) if saved
                   else sources.fetch(comp, cfg))
            # name page-ID-only competitors after the real page
            if comp["name"].startswith("Page ") and ads and ads[0]["page_name"]:
                for a in ads:
                    a["competitor"] = ads[0]["page_name"]
            if comp.get("own"):
                for a in ads:
                    a["own"] = True
            log.info("%s: %d active ads", comp["name"], len(ads))
            all_ads += ads
        except Exception as e:
            log.error("%s: fetch failed: %s", comp["name"], e)
            failures.append(comp["name"])
    if not all_ads:
        log.error("No ads fetched — leaving yesterday's dashboard in place.")
        sys.exit(1)

    # 2. filter: active, proven
    seen, cands = set(), []
    for a in all_ads:
        if a["ad_id"] in seen:
            continue
        seen.add(a["ad_id"])
        if cfg.get("only_active", True) and not a["is_active"]:
            continue
        if a.get("start_date") and (today - a["start_date"]).days < cfg.get("min_days_running", 0):
            continue
        cands.append(a)

    # 3. ad types: UGC check on videos (cached), video length, then tags
    cache = db.ugc_cache()
    for a in cands:
        if adtypes.is_video(a):
            a.update(ugc.classify(a, cfg, cache))
        else:
            a.update({"ugc_score": None, "style": "", "hook": "", "method": ""})
    db.save_ugc(cache)
    durations = db.durations()
    adtypes.measure(cands, durations)
    db.save_durations(durations)
    counts = {}
    for a in cands:
        a["ad_types"] = adtypes.tag(a, cfg)
        for t in a["ad_types"]:
            counts[t] = counts.get(t, 0) + 1
    log.info("%d ads scanned: %s", len(cands), ", ".join(f"{n} {t}" for t, n in counts.items()))

    # 4. score, rank, history. Our own ads are scored in a separate pool so they never change
    #    the competitor percentiles, and every one of them is kept for the quality-check tab.
    own_cands = [a for a in cands if a.get("own")]
    cands = [a for a in cands if not a.get("own")]
    rank.score(cands, cfg["ranking"]["weights"], today)
    ranked = rank.rank(cands, cfg["ranking"]["top_n"])
    own_ranked = []
    if own_cands:
        rank.score(own_cands, cfg["ranking"]["weights"], today)
        own_ranked = rank.rank(own_cands, len(own_cands))
    db.upsert_ads(all_ads, today.isoformat())
    prev = db.previous_ranks(today.isoformat())
    for a in ranked + own_ranked:
        a["prev_rank"] = prev.get(a["ad_id"])
        a["is_new"] = bool(prev) and a["ad_id"] not in prev
    db.save_ranking(ranked + own_ranked, today.isoformat())
    db.save_run(today.isoformat(), len(cands))

    # 5. dashboard (static images are saved next to it for the Recreate button)
    dashboard.save_static_images(ranked, os.path.dirname(cfg["dashboard"]["output"]) or ".")
    out = dashboard.render(ranked, {
        "run_date": today.isoformat(), "source": cfg["source"], "scanned": len(cands),
        "failures": failures, "claude": bool(os.environ.get("ANTHROPIC_API_KEY")) and cfg["ugc"]["use_claude"],
    }, cfg)
    log.info("Dashboard written to %s (%d ads)%s", out, len(ranked),
             f" — fetch failed for: {', '.join(failures)}" if failures else "")
    if cfg.get("own") and cfg["dashboard"].get("own_output"):
        out = dashboard.render(own_ranked, {
            "run_date": today.isoformat(), "source": cfg["source"], "scanned": len(own_cands),
            "failures": [f for f in failures if f in {o["name"] for o in cfg["own"]}],
            "claude": bool(os.environ.get("ANTHROPIC_API_KEY")) and cfg["ugc"]["use_claude"],
        }, cfg, page="own")
        log.info("Own-ads tab written to %s (%d ads)", out, len(own_ranked))


if __name__ == "__main__":
    main()
