"""Decide whether a video ad is UGC-style (creator/customer talking to camera, phone-shot,
unpolished) rather than a produced brand spot.

Two layers:
  1. A free text heuristic on the ad copy (always runs).
  2. Claude looking at the video thumbnail + copy (when ANTHROPIC_API_KEY is set).
     Results are cached in the database by ad_id, so each ad is only classified once.
"""
from __future__ import annotations

import json
import logging
import os
import re

log = logging.getLogger(__name__)

UGC_CUES = [
    r"\bi\b", r"\bi'm\b", r"\bi've\b", r"\bmy\b", r"\bme\b", r"\bwe\b",
    r"\bpov\b", r"\bhonestly\b", r"\bobsessed\b", r"\bnot gonna lie\b", r"\bngl\b",
    r"\bcan'?t believe\b", r"\bguys\b", r"\byou guys\b", r"\bstorytime\b", r"\bwait for it\b",
    r"\bpulled\b", r"\bripp?(ed|ing)?\b", r"\bunbox", r"\bhaul\b", r"\bmy reaction\b",
    r"\bthis is (insane|crazy|wild)\b", r"\bno way\b", r"\blet'?s go\b", r"\bwatch me\b",
    r"\bi tried\b", r"\breview\b", r"\b(he|she|they) said\b", r"\bjust\b",
]
BRAND_CUES = [
    r"\bintroducing\b", r"\bofficial\b", r"\blimited time\b", r"\bshop now\b",
    r"\b\d+% off\b", r"\bfree shipping\b", r"\bterms apply\b", r"\bavailable now\b",
    r"\bnew collection\b", r"®|™",
]
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def heuristic(ad: dict) -> float:
    text = f"{ad.get('body') or ''} {ad.get('title') or ''}".lower()
    if not text.strip():
        return 0.5
    ugc = sum(1 for p in UGC_CUES if re.search(p, text))
    brand = sum(1 for p in BRAND_CUES if re.search(p, text))
    ugc += min(len(EMOJI.findall(text)), 3) * 0.5
    score = 0.5 + 0.08 * ugc - 0.12 * brand
    return round(max(0.0, min(1.0, score)), 3)


PROMPT = """You are classifying a Meta (Facebook/Instagram) video ad for a competitor-research tool.

Is this ad UGC-style? UGC-style means it looks like it was filmed by a creator, customer or streamer
on a phone: a real person talking to camera, reacting, unboxing, opening packs, testimonial,
screen-recording of a live stream, selfie framing, casual setting, native captions.
NOT UGC: studio-produced brand spots, motion graphics, product-only renders, polished commercials.

Ad copy:
\"\"\"{copy}\"\"\"

Reply with JSON only: {{"ugc_score": <0.0-1.0>, "style": "<2-5 word label, e.g. 'pack opening reaction', 'talking-head testimonial'>", "hook": "<the likely opening hook in under 12 words>"}}"""


def claude_classify(ad: dict, model: str) -> dict | None:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    try:
        import anthropic
    except ImportError:
        log.warning("anthropic package not installed; skipping Claude classification")
        return None
    client = anthropic.Anthropic(api_key=key)
    content = []
    if ad.get("thumb_url"):
        content.append({"type": "image", "source": {"type": "url", "url": ad["thumb_url"]}})
    copy = (ad.get("body") or "")[:1500] + ("\n" + ad["title"] if ad.get("title") else "")
    content.append({"type": "text", "text": PROMPT.format(copy=copy or "(no copy)")})
    try:
        # room for the model's thinking plus the short JSON answer
        msg = client.messages.create(model=model, max_tokens=1024,
                                     messages=[{"role": "user", "content": content}])
        raw = next(b.text for b in msg.content if b.type == "text")
        data = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
        return {"ugc_score": float(data["ugc_score"]), "style": data.get("style", ""),
                "hook": data.get("hook", "")}
    except Exception as e:  # thumbnail URLs expire; bad JSON; rate limits
        log.warning("Claude classification failed for %s: %s", ad["ad_id"], e)
        return None


def classify(ad: dict, cfg: dict, cache: dict) -> dict:
    """Returns {'ugc_score', 'style', 'hook', 'method'}; uses/updates cache (ad_id -> result)."""
    hit = cache.get(ad["ad_id"])
    claude_on = cfg["ugc"].get("use_claude") and os.environ.get("ANTHROPIC_API_KEY")
    # reuse a cached answer, unless it was only a text guess and Claude is now available
    if hit and (hit["method"] == "claude" or not claude_on):
        return hit
    h = heuristic(ad)
    result = {"ugc_score": h, "style": "", "hook": "", "method": "heuristic"}
    if cfg["ugc"].get("use_claude"):
        c = claude_classify(ad, cfg["ugc"]["claude_model"])
        if c:
            # Claude sees the frame, so it dominates; the copy heuristic nudges it.
            result = {"ugc_score": round(0.8 * c["ugc_score"] + 0.2 * h, 3),
                      "style": c["style"], "hook": c["hook"], "method": "claude"}
    cache[ad["ad_id"]] = result
    return result
