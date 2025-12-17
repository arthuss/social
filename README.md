# Social Pipeline

TikTok-focused social media worker that (1) scrapes current trends (Google Trends + Trends24), (2) indexes the finished clips under `/TTS/local_tts/output`, (3) matches one clip per 30‑minute slot, and (4) uploads via the TikTok Open API. The limit of one slot every 30 minutes keeps you at **48 posts/day** without overwhelming the account.

## Layout

```text
/social
	/config            # YAML config (example + local secrets)
	/data              # cached trends, video index, upload log
	/logs              # rotating worker logs
	/src               # code (config, tags, videos, tiktok, worker, llm)
	/tests             # lightweight regression tests
```

Key data files:

- `data/trends_cache.json` – ranked snapshot of latest tags.
- `data/video_index.json` – metadata for every clip under `/TTS/local_tts/output`.
- `data/uploads_log.json` – every scheduled/uploaded slot so the worker can enforce limits.

## Setup

```bash
cd /home/sasch/social
source venv/bin/activate
pip install -r requirements.txt
pip install -e .
cp config/settings.example.yaml config/settings.yaml  # fill in tokens + paths
```

Update `config/settings.yaml`:

- `paths.video_output` – where finished clips + metadata live.
- `trends.google.geo` / `trends.trends24.regions` – which regions to watch (no Twitter API needed).
- `matching.llm` – toggle GPT-OSS via Ollama for semantic scoring.
- `schedule.post_interval_minutes` – stays at 30 for “one video per slot”.
- `apis.tiktok` – access token + client creds; mandatory for live uploads.

## CLI Commands

All entry points live under `social-pipeline` (Typer app):

```bash
social-pipeline refresh-trends     # scrape Google Trends + Trends24 and cache
social-pipeline index-videos       # rescan /TTS/local_tts/output into data/video_index.json
social-pipeline preview-matches    # show best video per trend (dry insight)
social-pipeline run-once --dry-run # plan the next 30-minute slot without uploading
social-pipeline worker             # keep running, one upload every post_interval_minutes
```

The worker automatically refreshes trends when the cache is older than `trends.refresh_minutes`, rebuilds the local video index when missing, and respects:

- `schedule.max_daily_posts` (default 48).
- `matching.max_video_reuse_per_day` (prevents spamming the same clip).

## Trend Sources

- **Google Trends** via `pytrends` (semi-official JSON interface). No Twitter credentials required.
- **Trends24** via HTML scraping with httpx + BeautifulSoup (best-effort, robust to minor layout changes).

Scores from all sources are normalized, deduplicated, and ranked before being persisted to `trends_cache.json` for downstream matching.

## Video Matching Flow

1. `videos/scan_local.py` walks `/TTS/local_tts/output`, pulling JSON sidecars or deriving metadata from filenames.
2. `videos/matcher.py` compares normalized keywords, title/description hits, and optional Ollama semantic scores against each ranked trend.
3. The worker picks the highest-ranking match that hasn’t exceeded the daily reuse limit and either uploads immediately or records the plan when running in `--dry-run` mode.

## Development & Tests

Run the regression tests with the repo root on `PYTHONPATH` (ensures the `src` package is visible):

```bash
cd /home/sasch/social
source venv/bin/activate
PYTHONPATH=. pytest
```

Useful extras:

- Logs stream to `logs/social.log` (rotating handler) plus the console.
- `sitecustomize.py` injects `/src` for tooling, but editable install (`pip install -e .`) keeps imports reliable for worker + CLI usage.

## Reviewer-Friendly Demo

TikTok’s App Review team often requests a screen recording. Use the prepared assets under `demo/`:

```bash
cd /home/sasch/social
./demo/make_blank_video.sh      # optional: creates a 2s placeholder MP4
./demo/run_demo.sh              # refresh trends, index demo clip, dry-run upload
```

The script copies `config/settings.demo.yaml` if needed, so production settings stay untouched. Capture the terminal output from `demo/run_demo.sh` for the submission, or read more in `demo/README.md`.

## Next Improvements

1. Add more sources (YouTube Trending, TikTok Discover RSS, Reddit hot topics) by extending `tags/fetch_trends.py`.
2. Persist long-term trend history in SQLite/Parquet for analytics.
3. Teach the worker to schedule drafts ahead of time (TikTok `schedule_time`) for prime-time bursts while keeping the 30‑minute cadence.  
