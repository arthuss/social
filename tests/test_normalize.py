from src.tags.normalize import normalize_tag


def test_normalize_tag_basic() -> None:
    assert normalize_tag("#AI Content!!") == "ai-content"
    assert normalize_tag("  Künstliche Intelligenz  ") == "kunstliche-intelligenz"
