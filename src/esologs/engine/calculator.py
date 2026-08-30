"""Calculation engine for interval merging and bounded uptime metrics."""

from esologs.domain.models import TimeInterval


def merge_intervals(intervals: list[TimeInterval]) -> list[TimeInterval]:
    """Merge overlapping or touching time intervals into continuous windows.

    Pure function that does not mutate the input list.

    Args:
        intervals: List of TimeInterval objects.

    Returns:
        A new list of merged, sorted, non-overlapping TimeInterval objects.
    """
    raise NotImplementedError


def calculate_bounded_uptime(
    intervals: list[TimeInterval], combat_start: int, combat_end: int
) -> tuple[int, float]:
    """Calculate the total active duration (ms) and uptime percentage within combat bounds.

    Args:
        intervals: List of TimeInterval objects representing active periods.
        combat_start: Timestamp (ms) representing the start of combat.
        combat_end: Timestamp (ms) representing the end of combat.

    Returns:
        Tuple containing (total_active_ms, uptime_percentage).

    Raises:
        ValueError: If combat_end <= combat_start.
    """
    raise NotImplementedError
