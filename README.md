# UGC Ad Radar

Every day it pulls your competitors' **active ads** from the Meta Ad Library, sorts them into
**UGC**, **Long form**, **Static** and **Produced** (filterable on the dashboard), ranks them by
inferred performance, and writes a dashboard to
`docs/index.html`. History is kept in `data/ads.db`, so the dashboard shows rank moves and
new ads since the day before.

## Setup (about 10 minutes)

1. **Apify token.** Make a free account at apify.com, then copy your API token from
   Settings → Integrations. US commercial ads aren't available from Meta's official API (it only
   returns ads that ran in the EU/UK), so an Apify Ad Library actor fetches them instead.
   Pay-per-result actors cost very little for a few hundred ads a day.
2. **Anthropic API key (recommended).** With this set, Claude looks at each video's thumbnail and
   copy to judge "is this UGC?", and labels the style and the hook. Each ad is classified once and
   cached. Without it, a text-only heuristic is used, which is noticeably less accurate.
3. **Put the folder in a GitHub repo.** Add the tokens under Settings → Secrets and variables →
   Actions as `APIFY_TOKEN` and `ANTHROPIC_API_KEY`.
4. **Turn on GitHub Pages.** Settings → Pages → Deploy from branch → `main`, folder `/docs`.
   The dashboard then lives at `https://<you>.github.io/<repo>/`. Private repos need a paid GitHub
   plan for Pages; otherwise download the `dashboard` artifact from each run.
5. Click **Actions → Daily UGC ad radar → Run workflow** once to test it. After that it runs
   daily at 6:17 am Halifax time.

To run it on your own machine instead:
```bash
pip install -r requirements.txt
export APIFY_TOKEN=... ANTHROPIC_API_KEY=...
python run.py && open docs/index.html
```

## Adding competitors

Paste their Ad Library URL into `config.yaml`. Page links (`view_all_page_id=`) are the most
precise. Keyword links (`q=`) need `page_name_filter` so other advertisers' ads are dropped. Keep
`sort_data[mode]=total_impressions` in the URL, because the ranking uses that order.

## How "best performing" is scored

Meta does not publish spend or impressions for commercial ads, so the score (0–100) combines
signals that track what advertisers do with their winners:

| Signal | Weight | Why |
|---|---|---|
| Impression order | 30% | Position in Meta's own "sort by total impressions" list for that brand |
| Longevity | 50% | Losing ads get switched off within days, so long runners are working |
| Variants | 0% | "N ads use this creative". Switched off: checked against our own ads' real results, more copies went with *less* spend |
| Placements | 20% | Runs across FB, IG, Messenger and Audience Network |

Each signal is a percentile across the day's candidates. Change the weights in `config.yaml`.
Ads younger than `min_days_running` (default 3) are skipped because they haven't proven anything yet.

## Ad types

| Type | What counts |
|---|---|
| UGC | Video that looks creator- or customer-shot (Claude or the text heuristic decides) |
| Long form | Video at least `ad_types.long_form_seconds` long (default 60). A UGC video can also be Long form |
| Static | Image, carousel or catalogue ad with no video |
| Produced | Any other video: brand spots, motion graphics |

The best `ranking.top_n` ads of each type are kept. Video length is read with `ffprobe` and
cached. Set `media_type: video` in `config.yaml` to go back to videos only.

## Notes
- Video and thumbnail links from the Ad Library expire after a while. Older history entries
  link to the ad's permanent Ad Library page instead.
- Apify actors scrape Meta's public Ad Library website. Check that this fits your own use
  and Meta's terms. To switch actors, change `apify.actor_id` and `apify.input`. The normaliser
  already reads the common field names.
- `python run.py --from-json saved.json` re-runs the pipeline on a saved export without fetching
  again, which helps when tuning weights.
