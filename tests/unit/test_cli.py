"""Unit tests for the CLI module."""

import pytest
from esologs.cli import build_parser, format_uptime_summary


def test_build_parser_valid_args() -> None:
    """Parser parses required and optional arguments correctly."""
    parser = build_parser()
    args = parser.parse_args(["--fixture", "data.json", "--ability", "106050", "--target", "1"])
    assert args.fixture == "data.json"
    assert args.ability == 106050
    assert args.target == 1


def test_build_parser_optional_target_defaults_to_none() -> None:
    """Target defaults to None if omitted."""
    parser = build_parser()
    args = parser.parse_args(["--fixture", "data.json", "--ability", "106050"])
    assert args.fixture == "data.json"
    assert args.ability == 106050
    assert args.target is None


def test_format_uptime_summary_with_target_and_name() -> None:
    """Formatting output includes formatted duration, target id, ability name, and percentage."""
    output = format_uptime_summary(
        combat_start=10000,
        combat_end=70000,
        ability_id=106050,
        ability_name="Major Vulnerability",
        target_id=1,
        active_ms=24000,
        uptime_pct=40.0,
    )
    assert "Combat Duration : 60.00s (60000 ms)" in output
    assert "Ability         : [106050] Major Vulnerability" in output
    assert "Target          : Target ID: 1" in output
    assert "Active Duration : 24.00s (24000 ms)" in output
    assert "True Uptime     : 40.00%" in output


def test_format_uptime_summary_without_target_and_name() -> None:
    """Formatting handles missing target and empty ability name gracefully."""
    output = format_uptime_summary(
        combat_start=0,
        combat_end=100000,
        ability_id=9999,
        ability_name="",
        target_id=None,
        active_ms=0,
        uptime_pct=0.0,
    )
    assert "Target          : All Targets" in output
    assert "Ability         : [9999]" in output
    assert "True Uptime     : 0.00%" in output
