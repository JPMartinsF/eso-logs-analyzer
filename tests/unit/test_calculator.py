"""Unit tests for interval merging engine and bounded uptime calculator."""

import math

import pytest

from esologs.domain.models import TimeInterval
from esologs.engine.calculator import calculate_bounded_uptime, merge_intervals

# ---------------------------------------------------------------------------
# merge_intervals Unit Tests
# ---------------------------------------------------------------------------


def test_merge_intervals_empty() -> None:
    """Empty list returns an empty list."""
    assert merge_intervals([]) == []


def test_merge_intervals_single() -> None:
    """Single interval returns a list with the same interval."""
    intervals = [TimeInterval(start=100, end=200)]
    assert merge_intervals(intervals) == [TimeInterval(start=100, end=200)]


def test_merge_intervals_disjoint() -> None:
    """Disjoint intervals remain separate and sorted."""
    intervals = [
        TimeInterval(start=100, end=200),
        TimeInterval(start=300, end=400),
    ]
    expected = [
        TimeInterval(start=100, end=200),
        TimeInterval(start=300, end=400),
    ]
    assert merge_intervals(intervals) == expected


def test_merge_intervals_unsorted_input() -> None:
    """Unsorted input list is properly sorted and merged."""
    intervals = [
        TimeInterval(start=300, end=400),
        TimeInterval(start=100, end=200),
    ]
    expected = [
        TimeInterval(start=100, end=200),
        TimeInterval(start=300, end=400),
    ]
    assert merge_intervals(intervals) == expected


def test_merge_intervals_fully_overlapping_and_nested() -> None:
    """Nested or identical intervals are collapsed into the outer interval."""
    # Outer first, nested second
    intervals1 = [
        TimeInterval(start=100, end=300),
        TimeInterval(start=150, end=250),
    ]
    assert merge_intervals(intervals1) == [TimeInterval(start=100, end=300)]

    # Nested first, outer second
    intervals2 = [
        TimeInterval(start=150, end=250),
        TimeInterval(start=100, end=300),
    ]
    assert merge_intervals(intervals2) == [TimeInterval(start=100, end=300)]

    # Identical intervals
    intervals3 = [
        TimeInterval(start=100, end=200),
        TimeInterval(start=100, end=200),
    ]
    assert merge_intervals(intervals3) == [TimeInterval(start=100, end=200)]


def test_merge_intervals_chained_partially_overlapping() -> None:
    """Chained overlapping intervals merge into a single continuous window."""
    intervals = [
        TimeInterval(start=100, end=200),
        TimeInterval(start=180, end=280),
        TimeInterval(start=250, end=350),
    ]
    assert merge_intervals(intervals) == [TimeInterval(start=100, end=350)]


def test_merge_intervals_touching_endpoints() -> None:
    """Touching intervals [start1, mid] and [mid, end2] merge because intervals are closed."""
    intervals = [
        TimeInterval(start=100, end=200),
        TimeInterval(start=200, end=300),
    ]
    assert merge_intervals(intervals) == [TimeInterval(start=100, end=300)]


def test_merge_intervals_does_not_mutate_input() -> None:
    """Pure function guarantee: the input list and its order are not mutated."""
    original = [
        TimeInterval(start=300, end=400),
        TimeInterval(start=100, end=200),
    ]
    original_copy = list(original)
    _ = merge_intervals(original)
    assert original == original_copy


# ---------------------------------------------------------------------------
# calculate_bounded_uptime Unit Tests
# ---------------------------------------------------------------------------


def test_calculate_bounded_uptime_empty_intervals() -> None:
    """Empty intervals return 0 active ms and 0.0% uptime."""
    total_ms, uptime_pct = calculate_bounded_uptime([], combat_start=100, combat_end=400)
    assert total_ms == 0
    assert uptime_pct == 0.0


def test_calculate_bounded_uptime_invalid_bounds_raises_value_error() -> None:
    """ValueError is raised when combat_end <= combat_start."""
    # Equal bounds
    with pytest.raises(ValueError, match="combat_end"):
        calculate_bounded_uptime([], combat_start=500, combat_end=500)

    # Inverted bounds
    with pytest.raises(ValueError, match="combat_end"):
        calculate_bounded_uptime([], combat_start=500, combat_end=400)


def test_calculate_bounded_uptime_disjoint_intervals() -> None:
    """Disjoint intervals inside combat bounds sum their durations."""
    intervals = [
        TimeInterval(start=100, end=200),  # 100ms
        TimeInterval(start=300, end=400),  # 100ms
    ]
    # combat: 0 to 500 (duration: 500ms), active: 200ms -> 40.0%
    total_ms, uptime_pct = calculate_bounded_uptime(intervals, combat_start=0, combat_end=500)
    assert total_ms == 200
    assert uptime_pct == 40.0


def test_calculate_bounded_uptime_fully_overlapping_and_nested() -> None:
    """Overlapping intervals are merged before uptime calculation."""
    intervals = [
        TimeInterval(start=100, end=300),
        TimeInterval(start=150, end=250),
    ]
    # combat: 100 to 300 (duration: 200ms), active: 200ms -> 100.0%
    total_ms, uptime_pct = calculate_bounded_uptime(intervals, combat_start=100, combat_end=300)
    assert total_ms == 200
    assert uptime_pct == 100.0


def test_calculate_bounded_uptime_chained_intervals() -> None:
    """Chained overlapping intervals are merged before uptime calculation."""
    intervals = [
        TimeInterval(start=100, end=200),
        TimeInterval(start=180, end=280),
        TimeInterval(start=250, end=350),
    ]
    # combat: 100 to 350 (duration: 250ms), active: 250ms -> 100.0%
    total_ms, uptime_pct = calculate_bounded_uptime(intervals, combat_start=100, combat_end=350)
    assert total_ms == 250
    assert uptime_pct == 100.0


def test_calculate_bounded_uptime_boundary_clipping() -> None:
    """Intervals spanning or clipping combat bounds are clamped to [combat_start, combat_end]."""
    # Spanning across combat bounds (0 to 500 in bounds 100 to 400)
    intervals_span = [TimeInterval(start=0, end=500)]
    total_ms, uptime_pct = calculate_bounded_uptime(
        intervals_span, combat_start=100, combat_end=400
    )
    assert total_ms == 300
    assert uptime_pct == 100.0

    # Clipping pre-start (50 to 250 in bounds 100 to 400 -> 100 to 250 = 150ms)
    intervals_pre = [TimeInterval(start=50, end=250)]
    total_ms_pre, uptime_pct_pre = calculate_bounded_uptime(
        intervals_pre, combat_start=100, combat_end=400
    )
    assert total_ms_pre == 150
    assert uptime_pct_pre == 50.0

    # Clipping post-end (250 to 450 in bounds 100 to 400 -> 250 to 400 = 150ms)
    intervals_post = [TimeInterval(start=250, end=450)]
    total_ms_post, uptime_pct_post = calculate_bounded_uptime(
        intervals_post, combat_start=100, combat_end=400
    )
    assert total_ms_post == 150
    assert uptime_pct_post == 50.0


def test_calculate_bounded_uptime_strictly_outside_bounds() -> None:
    """Intervals strictly outside combat bounds contribute 0ms."""
    intervals = [
        TimeInterval(start=50, end=90),
        TimeInterval(start=410, end=450),
    ]
    total_ms, uptime_pct = calculate_bounded_uptime(intervals, combat_start=100, combat_end=400)
    assert total_ms == 0
    assert uptime_pct == 0.0


def test_calculate_bounded_uptime_complex_mixture() -> None:
    """Complex scenario with outside intervals, overlapping intervals, and boundary clippings."""
    intervals = [
        TimeInterval(start=0, end=50),  # strictly before (0ms)
        TimeInterval(
            start=90, end=150
        ),  # merges with next -> [90, 200], clipped to [100, 200] (100ms)
        TimeInterval(start=140, end=200),
        TimeInterval(start=300, end=350),  # inside [300, 350] (50ms)
        TimeInterval(start=380, end=500),  # clipped to [380, 400] (20ms)
        TimeInterval(start=550, end=600),  # strictly after (0ms)
    ]
    # combat: 100 to 400 (duration: 300ms)
    # total active: 100 + 50 + 20 = 170ms
    # uptime: (170 / 300) * 100 = 56.666666666666664%
    total_ms, uptime_pct = calculate_bounded_uptime(intervals, combat_start=100, combat_end=400)
    assert total_ms == 170
    assert math.isclose(uptime_pct, (170 / 300) * 100.0, rel_tol=1e-9)
