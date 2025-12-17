from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from .config import get_settings
from .logging_utils import configure_logging
from .tags.rank_trends import load_snapshot, refresh_and_cache_trends
from .videos.matcher import VideoMatcher
from .videos.scan_local import build_video_index, load_video_index
from .worker.loop import WorkerLoop

app = typer.Typer(help="Social media trend-matching worker")
console = Console()


@app.command()
def refresh_trends() -> None:
    configure_logging()
    snapshot = refresh_and_cache_trends()
    console.print(f"Stored {len(snapshot.trends)} trends at {snapshot.generated_at}")
    for trend in snapshot.trends:
        display_text = trend.tag
        if trend.translated_tag:
            display_text += f" -> {trend.translated_tag}"
        console.print(f" - {display_text} (score: {trend.score:.2f})")


@app.command()
def index_videos() -> None:
    configure_logging()
    index = build_video_index()
    console.print(f"Indexed {len(index.videos)} videos")


@app.command()
def preview_matches(limit: int = typer.Option(5, help="How many trends to preview")) -> None:
    configure_logging()
    settings = get_settings()
    snapshot = load_snapshot(settings.paths.trends_cache)
    if snapshot is None:
        snapshot = refresh_and_cache_trends(settings)
    index = load_video_index(settings) or build_video_index(settings)

    matcher = VideoMatcher(settings)
    table = Table("Trend", "Video", "Score", "Overlap", "Semantic")
    for trend in snapshot.trends[:limit]:
        matches = matcher.score_trend(trend, index.videos, top_n=1)
        if not matches:
            continue
        match = matches[0]
        table.add_row(f"#{trend.normalized_tag}", match.video.title, f"{match.final_score:.2f}", f"{match.overlap_score:.2f}", f"{match.semantic_score:.2f}")
    console.print(table)


@app.command()
def run_once(dry_run: bool = typer.Option(True, help="Skip the actual TikTok upload")) -> None:
    configure_logging()
    worker = WorkerLoop(dry_run=dry_run)
    worker.run_once()


@app.command()
def worker(dry_run: bool = typer.Option(False, help="Run uploads as drafts if True")) -> None:
    configure_logging()
    loop = WorkerLoop(dry_run=dry_run)
    loop.run_forever()


if __name__ == "__main__":
    app()
