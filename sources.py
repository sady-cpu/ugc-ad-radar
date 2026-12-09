"""Fetch competitor ads and normalise them into one shape.

Normalised ad dict:
  ad_id, page_id, page_name, competitor, body, title, cta, link_url,
  start_date (date), is_active, platforms (list), variants (int),
  impression_pos (0-based position in Meta's impression-sorted list for that competitor),
  list_size, video_url, thumb_url, duration (seconds|None), display_format, eu_reach (int|None), library_url
"""
from __future__ import annotations

import json
import logging
import os
import time
from datetime import date, datetime, timezone
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import requests

log = logging.getLogger(__name__)
APIFY = "https://api.apify.com/v2"


# ---------------------------------------------------------------- helpers
def force_active(url: str, media_type: str = "all") -> str:
    """Rewrite an Ad Library URL so it only returns active ads of the chosen media type."""
    p = urlparse(url)
    q = parse_qs(p.query, keep_blank_values=True)
    q["media_type"] = [media_type]
    q["active_status"] = ["active"]
    return urlunparse(p._replace(query=urlencode({k: v[0] for k, v in q.items()}, safe="[]")))


def page_id_from_url(url: str) -> str | None:
    return parse_qs(urlparse(url).query).get("view_all_page_id", [None])[0]


def _get(d, *paths, default=None):
    """First non-empty value among dotted paths, e.g. _get(ad, 'snapshot.body.text', 'body')."""
    for path in paths:
        cur = d
        for part in path.split("."):
            if isinstance(cur, list):
                cur = cur[0] if cur else None
            if not isinstance(cur, dict):
                cur = None
                break
            cur = cur.get(part)
        if cur not in (None, "", [], {}):
            return cur
    return default


def _to_date(v) -> date | None:
    if v in (None, ""):
        return None
    try:
        if isinstance(v, (int, float)) or str(v).isdigit():
            ts = float(v)
            if ts > 1e12:
                ts /= 1000
            return datetime.fromtimestamp(ts, tz=timezone.utc).date()
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).date()
    except (ValueError, OSError):
        return None


def _seconds(v) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x / 1000 if x > 3600 else x  # some sources give milliseconds


# ---------------------------------------------------------------- Apify
def _fill(template, url, count):
    s = json.dumps(template).replace("{url}", url).replace('"{count}"', str(count))
    return json.loads(s)


def fetch_apify(comp: dict, cfg: dict) -> list[dict]:
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        raise RuntimeError("APIFY_TOKEN is not set")
    a = cfg["apify"]
    url = force_active(comp["url"], cfg.get("media_type", "all"))
    payload = _fill(a["input"], url, cfg.get("max_ads_per_competitor", 150))
    actor = a["actor_id"]
    hdr = {"Authorization": f"Bearer {token}"}

    run = requests.post(f"{APIFY}/acts/{actor}/runs", json=payload, headers=hdr, timeout=60)
    run.raise_for_status()
    run = run.json()["data"]
    deadline = time.time() + a.get("timeout_seconds", 900)
    while run["status"] in ("READY", "RUNNING") and time.time() < deadline:
        time.sleep(10)
        run = requests.get(f"{APIFY}/actor-runs/{run['id']}", headers=hdr, timeout=30).json()["data"]
    if run["status"] != "SUCCEEDED":
        raise RuntimeError(f"Apify run {run['id']} ended with status {run['status']}")

    items = requests.get(
        f"{APIFY}/datasets/{run['defaultDatasetId']}/items",
        params={"clean": "true", "format": "json"}, headers=hdr, timeout=120,
    ).json()
    return normalise_apify(items, comp)


def normalise_apify(items: list[dict], comp: dict) -> list[dict]:
    ads = []
    for pos, it in enumerate(items):
        ad_id = str(_get(it, "ad_archive_id", "adArchiveID", "ad_id", "id", default=""))
        if not ad_id:
            continue
        fmt = str(_get(it, "snapshot.display_format", "display_format", "displayFormat", default="")).upper()
        video = _get(it, "snapshot.videos.video_hd_url", "snapshot.videos.video_sd_url",
                     "snapshot.cards.video_hd_url", "snapshot.cards.video_sd_url",
                     "media.video_url", "video_url", "videoUrl")
        thumb = _get(it, "snapshot.videos.video_preview_image_url", "snapshot.cards.video_preview_image_url",
                     "media.video_preview_image_url", "video_preview_image_url", "thumbnail",
                     "snapshot.images.original_image_url", "snapshot.images.resized_image_url",
                     "snapshot.cards.original_image_url", "snapshot.cards.resized_image_url")
        dur = _get(it, "snapshot.videos.video_duration", "snapshot.videos.duration",
                   "snapshot.cards.video_duration", "video_duration", "videoDuration")
        platforms = _get(it, "publisher_platform", "publisher_platforms", "publisherPlatform", default=[])
        if isinstance(platforms, str):
            platforms = [platforms]
        ads.append({
            "ad_id": ad_id,
            "page_id": str(_get(it, "page_id", "pageID", "snapshot.page_id", default="")),
            "page_name": _get(it, "page_name", "pageName", "snapshot.page_name", default=""),
            "competitor": comp["name"],
            "body": _get(it, "snapshot.body.text", "snapshot.cards.body", "body", "ad_text", default=""),
            "title": _get(it, "snapshot.title", "snapshot.cards.title", "title", default=""),
            "cta": _get(it, "snapshot.cta_text", "cta_text", default=""),
            "link_url": _get(it, "snapshot.link_url", "snapshot.cards.link_url", "link_url", default=""),
            "start_date": _to_date(_get(it, "start_date", "startDate", "ad_delivery_start_time")),
            "is_active": bool(_get(it, "is_active", "isActive", default=True)),
            "platforms": [p.upper() for p in platforms],
            "variants": int(_get(it, "collation_count", "collationCount", default=1) or 1),
            "impression_pos": pos,
            "list_size": len(items),
            "video_url": video,
            "thumb_url": thumb,
            "duration": _seconds(dur),
            "display_format": fmt or ("VIDEO" if video else ""),
            "eu_reach": None,
            "library_url": f"https://www.facebook.com/ads/library/?id={ad_id}",
        })
    return _filter_page(ads, comp)


def _filter_page(ads, comp):
    f = (comp.get("page_name_filter") or "").lower().strip()
    if not f:
        return ads
    kept = [a for a in ads if f in (a["page_name"] or "").lower()]
    if not kept and ads:
        names = sorted({a["page_name"] for a in ads})[:10]
        log.warning("%s: page_name_filter %r matched nothing; keeping all. Pages seen: %s",
                    comp["name"], f, names)
        return ads
    # re-number positions inside the brand's own list
    for i, a in enumerate(kept):
        a["impression_pos"], a["list_size"] = i, len(kept)
    return kept


# ---------------------------------------------------------------- Meta official API
META_FIELDS = ("id,page_id,page_name,ad_creative_bodies,ad_creative_link_titles,ad_delivery_start_time,"
               "ad_delivery_stop_time,publisher_platforms,eu_total_reach,ad_snapshot_url")


def fetch_meta_api(comp: dict, cfg: dict) -> list[dict]:
    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        raise RuntimeError("META_ACCESS_TOKEN is not set")
    page_id = page_id_from_url(comp["url"])
    q = parse_qs(urlparse(comp["url"]).query).get("q", [None])[0]
    params = {
        "access_token": token,
        "ad_reached_countries": json.dumps(cfg["meta_api"]["countries"]),
        "ad_active_status": "ACTIVE",
        "media_type": cfg.get("media_type", "all").upper(),
        "fields": META_FIELDS,
        "limit": 100,
    }
    if page_id:
        params["search_page_ids"] = json.dumps([page_id])
    elif q:
        params["search_terms"] = q
    url = f"https://graph.facebook.com/{cfg['meta_api']['graph_version']}/ads_archive"
    rows, cap = [], cfg.get("max_ads_per_competitor", 150)
    while url and len(rows) < cap:
        r = requests.get(url, params=params, timeout=60)
        r.raise_for_status()
        body = r.json()
        rows += body.get("data", [])
        url, params = body.get("paging", {}).get("next"), None
    ads = []
    for pos, it in enumerate(rows[:cap]):
        ads.append({
            "ad_id": it["id"], "page_id": it.get("page_id", ""), "page_name": it.get("page_name", ""),
            "competitor": comp["name"],
            "body": (it.get("ad_creative_bodies") or [""])[0],
            "title": (it.get("ad_creative_link_titles") or [""])[0],
            "cta": "", "link_url": "",
            "start_date": _to_date(it.get("ad_delivery_start_time")),
            "is_active": not it.get("ad_delivery_stop_time"),
            "platforms": [p.upper() for p in it.get("publisher_platforms", [])],
            "variants": 1, "impression_pos": None, "list_size": None,
            "video_url": None, "thumb_url": None, "duration": None, "display_format": "",
            "eu_reach": it.get("eu_total_reach"),
            "library_url": f"https://www.facebook.com/ads/library/?id={it['id']}",
        })
    # the official API has no collation count: count identical copy as variants instead
    counts = {}
    for a in ads:
        counts[a["body"]] = counts.get(a["body"], 0) + 1
    for a in ads:
        a["variants"] = counts[a["body"]] if a["body"] else 1
    return _filter_page(ads, comp)


def fetch(comp: dict, cfg: dict) -> list[dict]:
    return (fetch_meta_api if cfg["source"] == "meta_api" else fetch_apify)(comp, cfg)
