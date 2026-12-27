from maska.entity import Entity
from maska.resolver import resolve


def test_longer_wins():
    a = Entity(0, 8, "PERSON", 0.85)
    b = Entity(0, 13, "PERSON", 0.6)
    assert resolve([a, b]) == [b]


def test_equal_length_higher_score_wins():
    a = Entity(5, 15, "RNOKPP", 0.5)
    b = Entity(5, 15, "PHONE", 0.95)
    assert resolve([a, b]) == [b]


def test_threshold_and_per_type_threshold():
    a = Entity(0, 3, "PERSON", 0.3)
    b = Entity(5, 9, "RNOKPP", 0.5)
    assert resolve([a, b]) == [b]
    assert resolve([a, b], thresholds={"RNOKPP": 0.9}) == []


def test_non_overlapping_kept_sorted():
    a = Entity(10, 12, "EMAIL", 0.9)
    b = Entity(0, 4, "PHONE", 0.9)
    assert resolve([a, b]) == [b, a]
