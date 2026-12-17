"""Turn raw signals into one 0-100 performance score.

Meta doesn't publish spend or impressions for commercial ads, so "best performing" is inferred
from what advertisers *do* with winners: keep them running, duplicate them across ad sets, push
them to more placements — plus Meta's own impression-sorted order when the source URL uses it.
Each signal becomes a 0-1 percentile across today's candidates; weights are renormalised over
the signals that are actually available.
"""
from __future__ import annotations

import math
from datetime import date


def _pct(values: list[float | None]) -> list[float | None]:
    known = sorted(v for v in values if v is not None)
    if not known:
        return [None] * len(values)
    n = len(known)
    out = []
    for v in values:
        if v is None:
            out.append(None)
        elif n == 1:
            out.append(1.0)
        else:  # average rank percentile, so ties share a value
            lo = sum(1 for k in known if k < v)
            eq = sum(1 for k in known if k == v)
            out.append((lo + (eq - 1) / 2) / (n - 1))
    return out


def score(ads: list[dict], weights: dict, today: date) -> list[dict]:
    for a in ads:
        a["days_running"] = (today - a["start_date"]).days if a.get("start_date") else None
    sig = {
        "longevity": [math.log1p(a["days_running"]) if a["days_running"] is not None else None for a in ads],
        "variants": [math.log1p(a.get("variants") or 1) for a in ads],
        "placements": [len(a.get("platforms") or []) or None for a in ads],
        "reach": [math.log1p(a["eu_reach"]) if a.get("eu_reach") else None for a in ads],
        # impression order is only comparable within a competitor's own list
        "impressions": [1 - a["impression_pos"] / max(a["list_size"] - 1, 1)
                        if a.get("impression_pos") is not None and a.get("list_size") else None for a in ads],
    }
    pct = {k: (v if k == "impressions" else _pct(v)) for k, v in sig.items()}
    for i, a in enumerate(ads):
        parts, wsum = {}, 0.0
        for k, w in weights.items():
            v = pct.get(k, [None] * len(ads))[i]
            if v is not None:
                parts[k] = round(v, 3)
                wsum += w
        total = sum(parts[k] * weights[k] for k in parts) / wsum if wsum else 0
        a["score"] = round(100 * total, 1)
        a["signals"] = parts
    return ads


def rescore(ads: list[dict], weights: dict) -> list[dict]:
    """Recompute scores from already-saved signal percentiles with the current weights, then re-rank.

    Used by --render-only, so a weight change in config.yaml shows up without a new scrape.
    """
    for a in ads:
        parts = a.get("signals") or {}
        used = {k: w for k, w in weights.items() if k in parts}
        wsum = sum(used.values())
        a["score"] = round(100 * sum(parts[k] * w for k, w in used.items()) / wsum, 1) if wsum else 0
    ads.sort(key=lambda a: (-a["score"], -(a.get("days_running") or 0)))
    for i, a in enumerate(ads, 1):
        a["rank"] = i
    return ads


def rank(ads: list[dict], top_n: int) -> list[dict]:
    """Keep the best `top_n` ads of each type (ad['ad_types']), ranked together by score."""
    ads = sorted(ads, key=lambda a: (-a["score"], -(a.get("days_running") or 0)))
    kept, per_type = [], {}
    for a in ads:
        types = a.get("ad_types") or ["UGC"]
        if any(per_type.get(t, 0) < top_n for t in types):
            kept.append(a)
            for t in types:
                per_type[t] = per_type.get(t, 0) + 1
    ads = kept
    for i, a in enumerate(ads, 1):
        a["rank"] = i
    return ads
