"""Core domain models for ESO Logs Analyzer."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CombatEvent:
    """Represents a single combat log event."""

    timestamp: int  # ms
    event_type: str
    ability_id: int
    ability_name: str
    source_id: int
    target_id: int
    duration: int  # ms


@dataclass(frozen=True, slots=True)
class TimeInterval:
    """Represents a closed time interval [start, end] in milliseconds."""

    start: int  # ms
    end: int  # ms

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError(
                f"Interval end ({self.end}) cannot be less than start ({self.start})"
            )


@dataclass(frozen=True, slots=True)
class UptimeResult:
    """Represents the calculated uptime statistics for an ability/target."""

    ability_id: int
    ability_name: str
    target_id: int
    total_active_ms: int
    combat_duration_ms: int
    uptime_percentage: float
