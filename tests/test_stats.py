from riglens.core.stats import Stats


def test_min_max_accumulates():
    stats = Stats()
    stats.update("a", 5.0)
    stats.update("a", 3.0)
    stats.update("a", 9.0)
    pair = stats.get("a")
    assert pair.minimum == 3.0
    assert pair.maximum == 9.0


def test_none_values_are_ignored():
    stats = Stats()
    stats.update("a", None)
    pair = stats.get("a")
    assert pair.minimum is None and pair.maximum is None


def test_clear_resets_everything():
    stats = Stats()
    stats.update("a", 1.0)
    stats.clear()
    assert len(stats) == 0
    assert stats.get("a").minimum is None
