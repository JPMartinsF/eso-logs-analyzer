"""Local JSON file ingestion adapter for ESO Logs data."""

import json
from pathlib import Path
from typing import Any

from esologs.domain.models import CombatEvent


def _extract_bounds(data: dict[str, Any]) -> tuple[int, int] | None:
    """Extract combat start and end timestamps from various JSON payload formats."""
    # 1. ESO Logs v2 GraphQL structure (reportData -> report -> fights)
    report = (
        data.get("data", {}).get("reportData", {}).get("report", {})
        if isinstance(data.get("data"), dict)
        else data.get("report", {})
    )
    if isinstance(report, dict):
        fights = report.get("fights")
        if isinstance(fights, list) and fights and isinstance(fights[0], dict):
            start = fights[0].get("startTime")
            end = fights[0].get("endTime")
            if isinstance(start, (int, float)) and isinstance(end, (int, float)):
                return int(start), int(end)

        start = report.get("startTime") or report.get("start_time")
        end = report.get("endTime") or report.get("end_time")
        if isinstance(start, (int, float)) and isinstance(end, (int, float)):
            return int(start), int(end)

    # 2. Flat / Direct dictionary structure
    start = data.get("startTime") or data.get("combat_start") or data.get("start_time")
    end = data.get("endTime") or data.get("combat_end") or data.get("end_time")
    if isinstance(start, (int, float)) and isinstance(end, (int, float)):
        return int(start), int(end)

    return None


def _extract_events_list(data: dict[str, Any]) -> list[Any]:
    """Extract raw events list from GraphQL or flat JSON payload."""
    report = (
        data.get("data", {}).get("reportData", {}).get("report", {})
        if isinstance(data.get("data"), dict)
        else data.get("report", {})
    )
    if isinstance(report, dict):
        events_container = report.get("events")
        if isinstance(events_container, dict):
            data_list = events_container.get("data")
            if isinstance(data_list, list):
                return data_list
        elif isinstance(events_container, list):
            return events_container

    events_container = data.get("events")
    if isinstance(events_container, dict):
        data_list = events_container.get("data")
        if isinstance(data_list, list):
            return data_list
    elif isinstance(events_container, list):
        return events_container

    return []


def _parse_event_dict(item: dict[str, Any]) -> CombatEvent | None:
    """Parse a single raw event dictionary into a CombatEvent instance."""
    # Timestamp
    ts = item.get("timestamp") if "timestamp" in item else item.get("startTime")
    if ts is None or not isinstance(ts, (int, float)):
        return None
    timestamp = int(ts)

    # Ability resolution
    ability_raw = item.get("ability")
    ability_id: int | None = None
    ability_name: str = ""

    if isinstance(ability_raw, dict):
        raw_id = ability_raw.get("id") or ability_raw.get("guid")
        if isinstance(raw_id, (int, float)):
            ability_id = int(raw_id)
        ability_name = str(ability_raw.get("name", ""))
    elif isinstance(ability_raw, (int, float)):
        ability_id = int(ability_raw)
    else:
        raw_id = item.get("ability_id") or item.get("abilityID") or item.get("abilityGameID")
        if isinstance(raw_id, (int, float)):
            ability_id = int(raw_id)
        ability_name = str(item.get("ability_name") or item.get("abilityName") or "")

    if ability_id is None:
        return None

    # Duration
    dur = item.get("duration", 0)
    if dur is None or not isinstance(dur, (int, float)) or dur < 0:
        return None
    duration = int(dur)

    # Event Type
    event_type = str(
        item.get("type") or item.get("event_type") or item.get("eventType") or "applybuff"
    )

    # Source & Target IDs
    src = (
        item.get("sourceID") if "sourceID" in item else item.get("source_id", item.get("source", 0))
    )
    tgt = (
        item.get("targetID") if "targetID" in item else item.get("target_id", item.get("target", 0))
    )
    source_id = int(src) if isinstance(src, (int, float)) else 0
    target_id = int(tgt) if isinstance(tgt, (int, float)) else 0

    return CombatEvent(
        timestamp=timestamp,
        event_type=event_type,
        ability_id=ability_id,
        ability_name=ability_name,
        source_id=source_id,
        target_id=target_id,
        duration=duration,
    )


def load_events_from_json(filepath: str | Path) -> tuple[int, int, list[CombatEvent]]:
    """Load combat fight bounds and events from a local JSON fixture file.

    Args:
        filepath: Path to the JSON file.

    Returns:
        A tuple of (combat_start_ms, combat_end_ms, events_list).

    Raises:
        FileNotFoundError: If the specified file cannot be found.
        ValueError: If JSON is invalid or combat bounds cannot be determined / are invalid.
    """
    path = Path(filepath)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Fixture file not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON file format: {path}") from exc

    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object at root of file: {path}")

    bounds = _extract_bounds(data)
    if bounds is None:
        raise ValueError(f"Missing or invalid fight time bounds in fixture: {path}")

    combat_start, combat_end = bounds
    if combat_end <= combat_start:
        raise ValueError(
            f"combat_end ({combat_end}) must be greater than combat_start ({combat_start})"
        )

    raw_events = _extract_events_list(data)
    parsed_events: list[CombatEvent] = []

    for item in raw_events:
        if not isinstance(item, dict):
            continue
        event = _parse_event_dict(item)
        if event is not None:
            parsed_events.append(event)

    return combat_start, combat_end, parsed_events
