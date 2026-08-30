from dataclasses import FrozenInstanceError

import pytest

from esologs.domain.models import CombatEvent, TimeInterval, UptimeResult


def test_combat_event_instantiation() -> None:
    event = CombatEvent(
        timestamp=1000,
        event_type="COMBAT_EVENT_DAMAGE",
        ability_id=12345,
        ability_name="Major Breach",
        source_id=1,
        target_id=2,
        duration=15000,
    )
    assert event.timestamp == 1000
    assert event.event_type == "COMBAT_EVENT_DAMAGE"
    assert event.ability_id == 12345
    assert event.ability_name == "Major Breach"
    assert event.source_id == 1
    assert event.target_id == 2
    assert event.duration == 15000


def test_combat_event_immutability() -> None:
    event = CombatEvent(
        timestamp=1000,
        event_type="COMBAT_EVENT_DAMAGE",
        ability_id=12345,
        ability_name="Major Breach",
        source_id=1,
        target_id=2,
        duration=15000,
    )
    with pytest.raises(FrozenInstanceError):
        event.timestamp = 2000  # type: ignore[misc]


def test_time_interval_valid() -> None:
    interval = TimeInterval(start=1000, end=2000)
    assert interval.start == 1000
    assert interval.end == 2000

    # Point interval (start == end) is also valid
    point_interval = TimeInterval(start=1000, end=1000)
    assert point_interval.start == 1000
    assert point_interval.end == 1000


def test_time_interval_invalid_raises_value_error() -> None:
    with pytest.raises(
        ValueError, match="Interval end \\(999\\) cannot be less than start \\(1000\\)"
    ):
        TimeInterval(start=1000, end=999)


def test_time_interval_immutability() -> None:
    interval = TimeInterval(start=1000, end=2000)
    with pytest.raises(FrozenInstanceError):
        interval.end = 3000  # type: ignore[misc]


def test_uptime_result_instantiation() -> None:
    result = UptimeResult(
        ability_id=12345,
        ability_name="Major Breach",
        target_id=2,
        total_active_ms=45000,
        combat_duration_ms=60000,
        uptime_percentage=75.0,
    )
    assert result.ability_id == 12345
    assert result.ability_name == "Major Breach"
    assert result.target_id == 2
    assert result.total_active_ms == 45000
    assert result.combat_duration_ms == 60000
    assert result.uptime_percentage == 75.0


def test_uptime_result_immutability() -> None:
    result = UptimeResult(
        ability_id=12345,
        ability_name="Major Breach",
        target_id=2,
        total_active_ms=45000,
        combat_duration_ms=60000,
        uptime_percentage=75.0,
    )
    with pytest.raises(FrozenInstanceError):
        result.uptime_percentage = 80.0  # type: ignore[misc]
