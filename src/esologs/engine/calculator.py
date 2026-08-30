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
    if not intervals:
        return []

    sorted_intervals = sorted(intervals, key=lambda item: (item.start, item.end))
    merged: list[TimeInterval] = [sorted_intervals[0]]

    for current in sorted_intervals[1:]:
        last = merged[-1]
        if current.start <= last.end:
            merged[-1] = TimeInterval(
                start=last.start,
                end=max(last.end, current.end),
            )
        else:
            merged.append(current)

    return merged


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
    if combat_end <= combat_start:
        raise ValueError(
            f"combat_end ({combat_end}) must be greater than combat_start ({combat_start})"
        )

    merged = merge_intervals(intervals)
    total_active_ms = 0
    combat_duration = combat_end - combat_start

    for interval in merged:
        if interval.end < combat_start or interval.start > combat_end:
            continue

        clipped_start = max(interval.start, combat_start)
        clipped_end = min(interval.end, combat_end)

        total_active_ms += clipped_end - clipped_start

    if total_active_ms == 0:
        return 0, 0.0

    uptime_percentage = (total_active_ms / combat_duration) * 100.0
    return total_active_ms, uptime_percentage
