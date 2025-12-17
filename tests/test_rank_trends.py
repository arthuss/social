from datetime import datetime, timezone

from src.tags.models import TrendRecord
from src.tags.rank_trends import rank_trends


def test_rank_trends_merges_sources() -> None:
    now = datetime.now(timezone.utc)
    records = [
        TrendRecord(tag="AI", source="google", score=1.0, timestamp=now),
        TrendRecord(tag="ai", source="trends24", score=0.5, timestamp=now),
        TrendRecord(tag="gaming", source="google", score=0.9, timestamp=now),
    ]
    ranked = rank_trends(records)
    assert ranked[0].normalized_tag == "ai"
    assert ranked[0].score > ranked[1].score
    assert set(ranked[0].sources) == {"google", "trends24"}
