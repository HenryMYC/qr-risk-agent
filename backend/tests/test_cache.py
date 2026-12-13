from app.services.cache import TTLCache


def test_ttl_cache_hit_and_expiry() -> None:
    now = [100.0]
    cache = TTLCache[str](ttl_seconds=5, clock=lambda: now[0])
    cache.put("key", "value")

    assert cache.get("key") == "value"
    now[0] = 105.0
    assert cache.get("key") is None


def test_ttl_cache_is_bounded_and_refreshes_lru_order() -> None:
    cache = TTLCache[str](max_entries=2, ttl_seconds=60)
    cache.put("first", "1")
    cache.put("second", "2")
    assert cache.get("first") == "1"
    cache.put("third", "3")

    assert cache.get("first") == "1"
    assert cache.get("second") is None
    assert cache.get("third") == "3"


def test_ttl_cache_clear_removes_all_entries() -> None:
    cache = TTLCache[str](ttl_seconds=60)
    cache.put("key", "value")

    cache.clear()

    assert len(cache) == 0
    assert cache.get("key") is None
