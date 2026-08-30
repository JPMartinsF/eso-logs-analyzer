"""Unit tests for the local JSON ingestion adapter."""

import json
from pathlib import Path

import pytest

from esologs.adapters.local_json import load_events_from_json
from esologs.domain.models import CombatEvent

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
SAMPLE_FIXTURE_PATH = FIXTURES_DIR / "vcr_sample_events.json"


def test_load_events_from_json_valid_fixture() -> None:
    """Loading the standard sample fixture parses combat bounds and all events correctly."""
    combat_start, combat_end, events = load_events_from_json(SAMPLE_FIXTURE_PATH)

    assert combat_start == 10000
    assert combat_end == 70000
    assert len(events) == 7

    # Verify event structure and immutability
    first_event = events[0]
    assert isinstance(first_event, CombatEvent)
    assert first_event.timestamp == 8000
    assert first_event.event_type == "applybuff"
    assert first_event.ability_id == 106050
    assert first_event.ability_name == "Major Vulnerability"
    assert first_event.source_id == 10
    assert first_event.target_id == 1
    assert first_event.duration == 6000


def test_load_events_from_json_str_path() -> None:
    """Accepts string filepath in addition to Path instances."""
    combat_start, combat_end, events = load_events_from_json(str(SAMPLE_FIXTURE_PATH))
    assert combat_start == 10000
    assert combat_end == 70000
    assert len(events) == 7


def test_load_events_from_json_flat_format(tmp_path: Path) -> None:
    """Supports flat JSON structure with top-level startTime, endTime, and events."""
    flat_data = {
        "startTime": 5000,
        "endTime": 25000,
        "events": [
            {
                "timestamp": 6000,
                "type": "applybuff",
                "ability_id": 106050,
                "ability_name": "Major Vulnerability",
                "source_id": 1,
                "target_id": 2,
                "duration": 4000,
            }
        ],
    }
    json_file = tmp_path / "flat_sample.json"
    json_file.write_text(json.dumps(flat_data), encoding="utf-8")

    combat_start, combat_end, events = load_events_from_json(json_file)
    assert combat_start == 5000
    assert combat_end == 25000
    assert len(events) == 1
    assert events[0].ability_id == 106050
    assert events[0].duration == 4000


def test_load_events_from_json_file_not_found() -> None:
    """Raises FileNotFoundError when the specified file does not exist."""
    with pytest.raises(FileNotFoundError):
        load_events_from_json("non_existent_file_path_12345.json")


def test_load_events_from_json_invalid_bounds(tmp_path: Path) -> None:
    """Raises ValueError when combat_end <= combat_start."""
    invalid_data = {
        "startTime": 50000,
        "endTime": 10000,
        "events": [],
    }
    json_file = tmp_path / "invalid_bounds.json"
    json_file.write_text(json.dumps(invalid_data), encoding="utf-8")

    with pytest.raises(ValueError, match="combat_end.*must be greater than combat_start"):
        load_events_from_json(json_file)


def test_load_events_from_json_missing_bounds(tmp_path: Path) -> None:
    """Raises ValueError when combat bounds are absent or cannot be resolved."""
    missing_bounds_data = {"events": []}
    json_file = tmp_path / "missing_bounds.json"
    json_file.write_text(json.dumps(missing_bounds_data), encoding="utf-8")

    with pytest.raises(ValueError, match="Missing or invalid fight time bounds"):
        load_events_from_json(json_file)


def test_load_events_from_json_malformed_records_skipped(tmp_path: Path) -> None:
    """Safely skips malformed event records while retaining valid events."""
    data_with_malformed = {
        "startTime": 1000,
        "endTime": 10000,
        "events": [
            "not a dict",
            {"timestamp": "invalid_number", "ability_id": 100},
            {"timestamp": 2000},  # missing ability
            {
                "timestamp": 3000,
                "ability": {"id": 106050, "name": "Major Vulnerability"},
                "duration": -500,
            },  # negative duration
            {
                "timestamp": 4000,
                "type": "applybuff",
                "ability": {"id": 106050, "name": "Major Vulnerability"},
                "sourceID": 1,
                "targetID": 2,
                "duration": 3000,
            },  # valid event
        ],
    }
    json_file = tmp_path / "malformed_events.json"
    json_file.write_text(json.dumps(data_with_malformed), encoding="utf-8")

    combat_start, combat_end, events = load_events_from_json(json_file)
    assert combat_start == 1000
    assert combat_end == 10000
    assert len(events) == 1
    assert events[0].timestamp == 4000
    assert events[0].duration == 3000
