from app.normalizers.unified import UnifiedNormalizer


def test_unified_normalizer_keeps_distinct_title_only_records_without_url() -> None:
    records = [
        {"title": "标题A", "content": None, "url": None},
        {"title": "标题B", "content": None, "url": None},
    ]

    normalized = UnifiedNormalizer().normalize(records)

    assert len(normalized) == 2
    assert normalized[0].dedupe_key == "标题A"
    assert normalized[1].dedupe_key == "标题B"


def test_unified_normalizer_preserves_source_rank_when_present() -> None:
    records = [
        {"title": "标题A", "rank": 7},
        {"title": "标题B", "rank": "9"},
    ]

    normalized = UnifiedNormalizer().normalize(records)

    assert normalized[0].rank == 7
    assert normalized[1].rank == 9
