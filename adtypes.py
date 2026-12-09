"""Sort every ad into the types the dashboard filters by.

  Static      image, carousel or catalogue ad with no video
  UGC         video that looks creator/customer-shot (see ugc.py)
  Produced    video that doesn't look UGC (brand spots, motion graphics)
  Long form   video at least `long_form_seconds` long; added on top of UGC/Produced

A video can be both UGC and Long form, so it shows under either filter.
Video length comes from the scraper when it provides it, otherwise ffprobe reads it from the
video file's header (cached by ad_id, so each video is measured once).
"""
from __future__ import annotations

import logging
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

log = logging.getLogger(__name__)

TYPES = ["UGC", "Long form", "Static", "Produced"]


def is_video(ad: dict) -> bool:
    return bool(ad.get("video_url")) or ad.get("display_format") == "VIDEO"


def _probe(url: str) -> float | None:
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", url],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()
        return round(float(out), 1) if out and out != "N/A" else None
    except (subprocess.TimeoutExpired, ValueError, OSError):
        return None


def measure(ads: list[dict], cache: dict) -> None:
    """Fill ad['duration'] for videos, from the scraper, the cache, or ffprobe."""
    todo = []
    for a in ads:
        if not is_video(a):
            continue
        if a.get("duration"):
            cache[a["ad_id"]] = a["duration"]
        elif a["ad_id"] in cache:
            a["duration"] = cache[a["ad_id"]]
        elif a.get("video_url"):
            todo.append(a)
    if not todo:
        return
    if not shutil.which("ffprobe"):
        log.warning("ffprobe not installed; %d videos have no length, so none are tagged Long form", len(todo))
        return
    with ThreadPoolExecutor(12) as ex:
        for a, d in zip(todo, ex.map(lambda x: _probe(x["video_url"]), todo)):
            a["duration"] = d
            if d:
                cache[a["ad_id"]] = d
    log.info("Measured %d video lengths (%d failed)", len(todo), sum(1 for a in todo if not a["duration"]))


def tag(ad: dict, cfg: dict) -> list[str]:
    t = cfg.get("ad_types", {})
    if not is_video(ad):
        return ["Static"]
    score = ad.get("ugc_score")
    tags = ["UGC" if score is not None and score >= cfg["ugc"]["min_score"] else "Produced"]
    if (ad.get("duration") or 0) >= t.get("long_form_seconds", 60):
        tags.append("Long form")
    return tags
